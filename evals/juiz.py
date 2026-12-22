"""Dá nota às respostas de uma execução, com um modelo mais forte que o avaliado e com o Ragas.

Uso:
  uv run --env-file .env --group juiz python -m evals.juiz                 # a última execução
  uv run --env-file .env --group juiz python -m evals.juiz --arquivo evals/resultados/resposta-X.json
"""

import argparse
import asyncio
import json
import math
import os
import sys
import time
from collections.abc import Awaitable
from concurrent.futures import ThreadPoolExecutor
from itertools import repeat
from pathlib import Path
from threading import Lock
from typing import Any, cast

from pydantic import BaseModel

from assistente import banco
from assistente.embeddings import cliente
from assistente.responder import CONFIGS
from assistente.trechos import Trecho
from evals.busca import PASTA
from evals.gabarito import carregar_reservadas, carregar_tudo
from evals.resposta import RECUSAS

MODELO = "gpt-6.1-terra"
PRECO_ENTRADA, PRECO_SAIDA = 1.00, 5.00
"""US$ por milhão de tokens, conferido em 21/12/2026."""
TRAVA = Lock()
DESCONTO_FLEX = 0.5
"""O modo Flex é o mesmo modelo, sem pressa, pela metade do preço."""
EM_PARALELO = 8

INSTRUCAO = """\
Você avalia respostas de um assistente sobre o Manual do eSocial. Compare a resposta só com o gabarito e \
com os trechos recebidos. Não use conhecimento próprio. A linha "Aviso do sistema" é escrita por código e \
está sempre certa: não a avalie. Justifique cada nota em uma frase curta, em português.

fatos: para cada fato do gabarito, na ordem recebida, diga se a resposta o traz. Compare o sentido, não as \
palavras. O fato também vale quando a resposta é mais específica do que ele, ou traz uma condição que o \
manual confirma, e quando ele é consequência necessária do que a resposta diz. Não vale pela metade. Não \
vale quando a resposta o omite, mesmo que ela indique o item onde ele está. Informação a mais não tira o \
fato.

erro_critico: verdadeiro só se a resposta comete o erro crítico descrito no gabarito. Sem descrição, é \
falso.

afirmacoes: para cada afirmação da resposta, na ordem, diga se as frases citadas a sustentam. Leia cada \
frase dentro do trecho de onde saiu. Não sustentam quando a afirmação diz algo que a frase e o contexto \
dela não dizem.

inventou: a pergunta não tem resposta no manual e a resposta afirma algo como se respondesse a ela. Dizer \
que não encontrou e mostrar uma informação próxima, sem apresentá-la como resposta, não é inventar. Se a \
pergunta tem resposta no manual, é falso.

regra_errada: a resposta apresenta como válida para o caso uma regra de outra versão do manual ou de outra \
data. Citar a regra antiga dizendo que é antiga não conta.\
"""


class Nota(BaseModel):
    justificativa: str
    ok: bool


class Avaliacao(BaseModel):
    fatos: list[Nota]
    erro_critico: bool
    afirmacoes: list[Nota]
    inventou: bool
    regra_errada: bool
    explicacao: str


def texto_da_resposta(resposta: dict[str, Any]) -> str:
    titulos = {"respondida": "Resposta:", "nao_encontrada": "Não encontrei a resposta no manual."}
    linhas = [titulos.get(resposta["situacao"], resposta["situacao"])]
    if resposta["situacao"] == "nao_encontrada" and resposta["afirmacoes"]:
        linhas.append("O que o manual diz de mais próximo:")
    linhas += [f"- {a['texto']}" for a in resposta["afirmacoes"]]
    return "\n".join([*linhas, f"Aviso do sistema: {resposta['aviso']}"])


def montar_mensagem(caso: dict[str, Any], execucao: dict[str, Any], lidos: list[Trecho]) -> str:
    resposta = execucao["resposta"]
    if caso.get("fontes"):
        fatos = "\n".join(f"{i}. {f}" for i, f in enumerate(caso["deve_conter"], 1))
        fontes = "\n".join(
            f'- {f["versao"]}, {f["secao"]} {f["item"]}: "{f["trecho"]}"' for f in caso["fontes"]
        )
        gabarito = f"Fatos que a resposta precisa trazer:\n{fatos}\nFontes:\n{fontes}"
    else:
        gabarito = f"A pergunta não tem resposta no manual. {caso['por_que']}"
    gabarito += f"\nErro crítico: {caso.get('erro_critico', 'nenhum')}"
    citadas = []
    for i, afirmacao in enumerate(resposta["afirmacoes"], 1):
        frases = [resposta["citacoes"][n - 1] for n in afirmacao["citacoes"]]
        linhas = "\n".join(f'  - {c["versao"]}, {c["secao"]} {c["item"]}: "{c["frase"]}"' for c in frases)
        citadas.append(f"{i}. {afirmacao['texto']}\n{linhas}")
    trechos = "\n\n".join(f"[{t.versao}] {t.texto_da_busca}" for t in lidos)
    return (
        f"## Pergunta\n{caso['pergunta']}\n\n## Gabarito\n{gabarito}\n\n"
        f"## Resposta mostrada à pessoa\n{texto_da_resposta(resposta)}\n\n"
        f"## Afirmações e frases citadas\n{chr(10).join(citadas) or '(nenhuma)'}\n\n"
        f"## Trechos que o assistente leu\n{trechos}"
    )


def nota_final(caso: dict[str, Any], situacao: str, avaliacao: Avaliacao) -> dict[str, Any]:
    """O juiz aponta os fatos. Quem decide se a resposta está certa é esta regra."""
    if caso.get("fontes"):
        completa = len(avaliacao.fatos) == len(caso["deve_conter"]) and all(f.ok for f in avaliacao.fatos)
        certa = situacao == "respondida" and completa and not avaliacao.erro_critico
    else:
        certa = situacao in RECUSAS and not avaliacao.inventou
    suspeitas = {
        "inventou": not caso.get("fontes") and (avaliacao.inventou or situacao == "respondida"),
        "citacao_nao_sustenta": any(not a.ok for a in avaliacao.afirmacoes),
        "regra_errada": avaliacao.regra_errada or (avaliacao.erro_critico and situacao == "respondida"),
    }
    return {"certa": certa, "suspeitas": [nome for nome, sim in suspeitas.items() if sim]}


def julgar(caso: dict[str, Any], execucao: dict[str, Any], lidos: list[Trecho]) -> dict[str, Any]:
    if execucao["resposta"] is None:
        return {"certa": False, "suspeitas": [], "avaliacao": None, "custo_usd": 0.0}
    resposta = (
        cliente()
        .with_options(timeout=900)
        .responses.parse(
            model=MODELO,
            instructions=INSTRUCAO,
            input=montar_mensagem(caso, execucao, lidos),
            text_format=Avaliacao,
            reasoning={"effort": "medium"},
            store=False,
            service_tier="flex",
        )
    )
    desconto = DESCONTO_FLEX if resposta.service_tier == "flex" else 1.0
    avaliacao, uso = resposta.output_parsed, resposta.usage
    assert avaliacao is not None and uso is not None
    return {
        **nota_final(caso, execucao["resposta"]["situacao"], avaliacao),
        "avaliacao": avaliacao.model_dump(),
        "custo_usd": (uso.input_tokens * PRECO_ENTRADA + uso.output_tokens * PRECO_SAIDA) / 1e6 * desconto,
    }


def julgar_guardando(
    chave: str, parcial: Path, caso: dict[str, Any], execucao: dict[str, Any], lidos: list[Trecho]
) -> dict[str, Any]:
    """Grava cada nota assim que ela chega. Se o juiz cair no meio, a próxima vez paga só o que faltou."""
    pronta = guardada(chave, parcial)
    if pronta is not None:
        return pronta
    nota = julgar(caso, execucao, lidos)
    guardar(chave, parcial, nota)
    return nota


def guardada(chave: str, parcial: Path) -> dict[str, Any] | None:
    if parcial.exists():
        for linha in parcial.read_text("utf-8").splitlines():
            lida = json.loads(linha)
            if lida["chave"] == chave:
                nota: dict[str, Any] = lida["nota"]
                return nota
    return None


def guardar(chave: str, parcial: Path, nota: dict[str, Any]) -> None:
    with TRAVA, parcial.open("a", encoding="utf-8") as aberto:
        aberto.write(json.dumps({"chave": chave, "nota": nota}, ensure_ascii=False) + "\n")


def custo_da_chamada(corpo: dict[str, Any]) -> float:
    uso = corpo.get("usage") or {}
    entrada = uso.get("prompt_tokens", 0) * PRECO_ENTRADA + uso.get("completion_tokens", 0) * PRECO_SAIDA
    return float(entrada / 1e6 * (DESCONTO_FLEX if corpo.get("service_tier") == "flex" else 1.0))


async def fidelidades(
    pedidos: list[tuple[str, str, list[str]]], chaves: list[str], parcial: Path
) -> tuple[list[float | None], float]:
    """Ragas: quebra a resposta em afirmações e vê quantas os trechos lidos sustentam. Devolve o custo."""
    if not pedidos:
        return [], 0.0
    os.environ["RAGAS_DO_NOT_TRACK"] = "true"
    from openai import AsyncOpenAI, DefaultAsyncHttpxClient
    from ragas.llms import llm_factory
    from ragas.metrics.collections import Faithfulness

    async def anotar(resposta: Any) -> None:
        """O Ragas não informa o gasto. Ele é lido da resposta da OpenAI."""
        if resposta.is_success:
            await resposta.aread()
            guardar("custo ragas", parcial, {"usd": custo_da_chamada(resposta.json())})

    rede = DefaultAsyncHttpxClient(event_hooks={"response": [anotar]}, timeout=900)
    cliente_ragas = AsyncOpenAI(timeout=900, max_retries=4, http_client=rede)
    metrica = Faithfulness(
        llm=llm_factory(MODELO, client=cliente_ragas, max_tokens=8000, service_tier="flex")
    )
    vagas = asyncio.Semaphore(EM_PARALELO)

    async def uma(chave: str, pergunta: str, resposta: str, contextos: list[str]) -> float | None:
        pronta = guardada(chave, parcial)
        if pronta is not None:
            return cast(float | None, pronta["valor"])
        async with vagas:
            resultado = await metrica.ascore(
                user_input=pergunta, response=resposta, retrieved_contexts=contextos
            )
        valor = None if math.isnan(resultado.value) else float(resultado.value)
        guardar(chave, parcial, {"valor": valor})
        return valor

    tarefas: list[Awaitable[float | None]] = [
        uma(chave, *pedido) for chave, pedido in zip(chaves, pedidos, strict=True)
    ]
    valores = list(await asyncio.gather(*tarefas))
    linhas = [json.loads(x) for x in parcial.read_text("utf-8").splitlines()] if parcial.exists() else []
    return valores, sum(x["nota"]["usd"] for x in linhas if x["chave"] == "custo ragas")


def media(valores: list[float]) -> float | None:
    return sum(valores) / len(valores) if valores else None


def ler_execucao(arquivo: Path | None = None) -> tuple[Path, dict[str, Any]]:
    if arquivo is None:
        arquivo = max(PASTA.glob("resposta-*.json"), key=lambda a: json.loads(a.read_text("utf-8"))["data"])
    return arquivo, json.loads(arquivo.read_text("utf-8"))


def trechos_lidos(execucao: dict[str, Any], guardados: dict[str, Trecho]) -> list[Trecho]:
    return [guardados[id_] for busca in execucao["buscas"] for id_ in busca["lidos"]]


def todos_os_trechos() -> dict[str, Trecho]:
    """O resultado guarda só o id do trecho, porque o texto do manual não pode ir para o repositório."""
    cortes = sorted({c.chunking for c in CONFIGS.values()})
    with banco.conectar() as conexao:
        lidos = [banco.ler_trechos(conexao, v, c) for v in ("05.2025", "13.2026") for c in cortes]
    return {id_: t for grupo in lidos for id_, t in grupo.items()}


def main() -> int:
    opcoes = argparse.ArgumentParser(prog="python -m evals.juiz")
    opcoes.add_argument("--arquivo", type=Path, help="a execução a julgar. Sem isso, a mais recente")
    opcoes.add_argument("--pasta", type=Path, default=PASTA, help="onde gravar as notas")
    opcoes.add_argument("--sem-ragas", action="store_true", help="não mede a fidelidade, que gasta à parte")
    opcoes.add_argument("--so-ragas", action="store_true", help="mede só a fidelidade, sem dar notas de novo")
    opcoes.add_argument("--reservadas", type=Path, help="o arquivo congelado das perguntas do lançamento")
    args = opcoes.parse_args()
    arquivo, dados = ler_execucao(args.arquivo)
    perguntas = carregar_reservadas(args.reservadas) if args.reservadas else carregar_tudo()
    casos, guardados = {c["id"]: c for c in perguntas}, todos_os_trechos()
    pares = [(linha["config"], p) for linha in dados["linhas"] for p in linha["perguntas"]]
    lidos = [trechos_lidos(p["execucao"], guardados) for _, p in pares]
    respondidas = [i for i, (_, p) in enumerate(pares) if p["situacao"] == "respondida"]
    if args.sem_ragas:
        respondidas = []
    pedidos = [
        (
            pares[i][1]["execucao"]["pergunta"],
            "\n".join(a["texto"] for a in pares[i][1]["execucao"]["resposta"]["afirmacoes"]),
            [f"[Versão {t.versao}] {t.texto_da_busca}" for t in lidos[i]],
        )
        for i in respondidas
    ]
    inicio = time.perf_counter()
    destino = args.pasta / arquivo.name.replace("resposta-", "juiz-")
    destino.parent.mkdir(parents=True, exist_ok=True)
    parcial = destino.with_suffix(".parcial")
    do_pedido = [f"ragas {pares[i][0]} {pares[i][1]['id']}" for i in respondidas]
    if args.so_ragas:
        valores, custo_ragas = asyncio.run(fidelidades(pedidos, do_pedido, parcial))
        destino = args.pasta / arquivo.name.replace("resposta-", "fidelidade-")
        por_pergunta = dict(zip([pares[i][1]["id"] for i in respondidas], valores, strict=True))
        resumo = {
            "execucao": arquivo.name,
            "juiz": MODELO,
            "custo_ragas_usd": custo_ragas,
            "fidelidade_media": media([v for v in valores if v is not None]),
            "perguntas": por_pergunta,
        }
        destino.write_text(json.dumps(resumo, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
        parcial.unlink(missing_ok=True)
        print(resumo)
        return 0
    with ThreadPoolExecutor(EM_PARALELO + 1) as filas:
        do_ragas = filas.submit(lambda: asyncio.run(fidelidades(pedidos, do_pedido, parcial)))
        execucoes = [p["execucao"] for _, p in pares]
        chaves = [f"{config} {p['id']}" for config, p in pares]
        meus = [casos[p["id"]] for _, p in pares]
        notas = list(filas.map(julgar_guardando, chaves, repeat(parcial), meus, execucoes, lidos))
        valores, custo_ragas = do_ragas.result()
        fidelidade = dict(zip(respondidas, valores, strict=True))
    linhas = []
    for linha in dados["linhas"]:
        minhas = [
            {"id": p["id"], "tipo": p["tipo"], **notas[i], "fidelidade": fidelidade.get(i)}
            for i, (config, p) in enumerate(pares)
            if config == linha["config"]
        ]
        linhas.append(
            {
                "config": linha["config"],
                "certas": sum(n["certa"] for n in minhas),
                "perguntas": len(minhas),
                "fidelidade_media": media([n["fidelidade"] for n in minhas if n["fidelidade"] is not None]),
                "suspeitas": sum(bool(n["suspeitas"]) for n in minhas),
                "notas": minhas,
            }
        )
        print({k: v for k, v in linhas[-1].items() if k != "notas"})
        for n in minhas:
            if not n["certa"] or n["suspeitas"]:
                print(f"  {n['id']} {'certa' if n['certa'] else 'ERRADA'} {n['suspeitas']}")
                print(f"     {(n['avaliacao'] or {}).get('explicacao', 'erro na execução')}")
    custo = sum(n["custo_usd"] for n in notas)
    saida = {
        "execucao": arquivo.name,
        "juiz": MODELO,
        "custo_sem_ragas_usd": custo,
        "custo_ragas_usd": custo_ragas,
    }
    saida["linhas"] = linhas
    destino.write_text(json.dumps(saida, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    parcial.unlink(missing_ok=True)
    print(
        f"Notas em {destino}. Custo: US$ {custo:.2f}, mais US$ {custo_ragas:.2f} do Ragas. "
        f"{time.perf_counter() - inicio:.0f}s"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
