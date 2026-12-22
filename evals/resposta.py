"""Responde o gabarito de desenvolvimento e confere o que o código consegue conferir sozinho, sem juiz.

Uso:
  uv run --env-file .env python -m evals.resposta             # roda e grava em evals/resultados
  uv run python -m evals.resposta --relatorio                 # refaz o relatório com a última execução
"""

import argparse
import json
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from functools import cache
from pathlib import Path
from typing import Any

from assistente import banco, llm
from assistente.busca import Buscador
from assistente.embeddings import conferir_chave, gerar
from assistente.leitura import itens_do_manual
from assistente.responder import CONFIGS, PARA_O_MODELO, Assistente
from evals.busca import PASTA, estado_do_codigo
from evals.gabarito import carregar
from evals.metricas import percentil

EM_PARALELO = 4
RELATORIO = Path("docs/relatorios/onda-4-resposta.md")


def conferir(caso: dict[str, Any], execucao: dict[str, Any]) -> dict[str, Any]:
    """Compara com o gabarito. `fontes_citadas` conta as fontes do gabarito que a resposta citou."""
    resposta = execucao["resposta"] or {"situacao": "erro", "citacoes": []}
    citadas = {(c["versao"], c["secao"], c["item"]) for c in resposta["citacoes"]}
    fontes = caso.get("fontes", [])
    achadas = [
        any(v == f["versao"] and f["secao"] in s and i == f["item"] for v, s, i in citadas) for f in fontes
    ]
    return {
        "id": caso["id"],
        "tipo": caso["tipo"],
        "situacao": resposta["situacao"],
        "situacao_esperada": "respondida" if fontes else "nao_encontrada",
        "fontes": len(fontes),
        "fontes_citadas": sum(achadas),
        "execucao": execucao,
    }


def resumir(linhas: list[dict[str, Any]]) -> dict[str, Any]:
    com_fonte = [x for x in linhas if x["fontes"]]
    sem_fonte = [x for x in linhas if not x["fontes"]]
    execucoes = [x["execucao"] for x in linhas]
    segundos = [e["segundos"] for e in execucoes]
    return {
        "perguntas_com_resposta": len(com_fonte),
        "respondidas": sum(x["situacao"] == "respondida" for x in com_fonte),
        "recusas_indevidas": sum(x["situacao"] == "nao_encontrada" for x in com_fonte),
        "perguntas_sem_resposta": len(sem_fonte),
        "recusas_certas": sum(x["situacao"] == "nao_encontrada" for x in sem_fonte),
        "erros": sum(x["situacao"] == "erro" for x in linhas),
        "fontes": sum(x["fontes"] for x in linhas),
        "fontes_citadas": sum(x["fontes_citadas"] for x in linhas),
        "corrigidas": sum(len(e["problemas"]) > 1 for e in execucoes),
        "barradas": sum(len(e["problemas"]) > 1 and bool(e["problemas"][-1]) for e in execucoes),
        "custo_medio_usd": sum(e["custo_usd"] for e in execucoes) / len(execucoes),
        "custo_maximo_usd": max(e["custo_usd"] for e in execucoes),
        "latencia_p50_s": percentil(segundos, 50),
        "latencia_p95_s": percentil(segundos, 95),
    }


def uma_por_linha(saida: dict[str, Any]) -> str:
    """JSON com uma pergunta por linha. Indentado por inteiro, passaria de 19 mil linhas."""
    soltas = [p for linha in saida["linhas"] for p in linha["perguntas"]]
    numeradas = [
        {**linha, "perguntas": [f"@@{soltas.index(p)}@@" for p in linha["perguntas"]]}
        for linha in saida["linhas"]
    ]
    texto = json.dumps({**saida, "linhas": numeradas}, ensure_ascii=False, indent=1)
    for i, pergunta in enumerate(soltas):
        texto = texto.replace(f'"@@{i}@@"', json.dumps(pergunta, ensure_ascii=False))
    return texto + "\n"


def rodar(pasta: Path) -> Path:
    conferir_chave()
    casos = carregar()
    ler_itens = cache(itens_do_manual)
    for versao in ("05.2025", "13.2026"):
        ler_itens(versao)
    codigo = estado_do_codigo()

    def responder(config: str, minhas: list[dict[str, Any]]) -> list[dict[str, Any]]:
        """Cada fila tem sua conexão, porque o Buscador guarda os tempos da última busca."""
        with banco.conectar() as conexao:
            buscador = cache(lambda v, c: Buscador(conexao, v, c, gerar))
            assistente = Assistente(buscador, ler_itens)
            for versao in ("05.2025", "13.2026"):
                buscador(versao, CONFIGS[config].chunking)
            return [conferir(c, assistente.perguntar(c["pergunta"], config).para_gravar()) for c in minhas]

    linhas = []
    for config in CONFIGS:
        inicio = time.perf_counter()
        with ThreadPoolExecutor(EM_PARALELO) as filas:
            partes = filas.map(lambda i, c=config: responder(c, casos[i::EM_PARALELO]), range(EM_PARALELO))
            perguntas = sorted((x for parte in partes for x in parte), key=lambda x: x["id"])
        linhas.append({"config": config, **resumir(perguntas), "perguntas": perguntas})
        print(f"{config}: {len(perguntas)} perguntas em {time.perf_counter() - inicio:.0f}s", flush=True)
    agora = datetime.now(UTC)
    saida = {
        "data": agora.isoformat(timespec="seconds"),
        **codigo,
        "modelo": llm.MODELO,
        "esforco": llm.ESFORCO,
        "trechos_por_pergunta": PARA_O_MODELO,
        "em_paralelo": EM_PARALELO,
        "linhas": linhas,
    }
    pasta.mkdir(parents=True, exist_ok=True)
    arquivo = pasta / f"resposta-{agora:%Y-%m-%d-%H%M}.json"
    arquivo.write_text(uma_por_linha(saida), encoding="utf-8")
    return arquivo


def _numero(valor: float, casas: int = 1) -> str:
    return f"{valor:.{casas}f}".replace(".", ",")


def escrever_relatorio() -> None:
    arquivo = max(PASTA.glob("resposta-*.json"), key=lambda a: json.loads(a.read_text("utf-8"))["data"])
    dados = json.loads(arquivo.read_text("utf-8"))
    sem_commit = " Havia arquivos versionados fora do commit." if dados["codigo_sem_commit"] else ""
    texto = [
        "# Onda 4: a resposta, sem juiz",
        "",
        "Gerado por `uv run python -m evals.resposta --relatorio`. Não edite à mão.",
        "",
        f"Execução de {dados['data']}, commit `{dados['commit'][:7]}`, modelo `{dados['modelo']}`, esforço "
        f"`{dados['esforco']}`, {dados['trechos_por_pergunta']} trechos por pergunta. "
        f"Dados: [`{arquivo.name}`](../../evals/resultados/{arquivo.name}).{sem_commit}",
        "",
        "**Não mede se a resposta está certa.** Isso depende do juiz, na onda 5. Aqui o código confere só "
        "a situação devolvida, as citações, o custo e o tempo.",
        "",
        "| Configuração | Responderam, com resposta no manual | Recusas certas | "
        "Fontes do gabarito citadas | Corrigidas / barradas | Custo médio / máximo | Latência p50 / p95 |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for x in dados["linhas"]:
        texto.append(
            f"| {x['config']} | {x['respondidas']} de {x['perguntas_com_resposta']} "
            f"| {x['recusas_certas']} de {x['perguntas_sem_resposta']} "
            f"| {x['fontes_citadas']} de {x['fontes']} | {x['corrigidas']} / {x['barradas']} "
            f"| US$ {_numero(x['custo_medio_usd'], 5)} / {_numero(x['custo_maximo_usd'], 5)} "
            f"| {_numero(x['latencia_p50_s'])} s / {_numero(x['latencia_p95_s'])} s |"
        )
    texto += [
        "",
        f"Latência medida com {dados['em_paralelo']} perguntas ao mesmo tempo. O custo varia com o "
        "desconto de cache da OpenAI.",
        "",
        "## Pergunta por pergunta",
        "",
        "Fontes: quantas do gabarito a resposta citou. Uma resposta pode estar certa citando outro item.",
        "",
        "| Pergunta | Tipo | " + " | ".join(x["config"] for x in dados["linhas"]) + " |",
        "| --- | --- | --- | --- |",
    ]
    for lado_a_lado in zip(*(x["perguntas"] for x in dados["linhas"]), strict=True):
        celulas = []
        for x in lado_a_lado:
            alerta = "" if x["situacao"] == x["situacao_esperada"] else " ⚠️"
            celulas.append(f"`{x['situacao']}`{alerta}, {x['fontes_citadas']}/{x['fontes']}")
        texto.append(f"| {lado_a_lado[0]['id']} | {lado_a_lado[0]['tipo']} | {' | '.join(celulas)} |")
    RELATORIO.write_text("\n".join(texto) + "\n", encoding="utf-8")
    print(f"Relatório em {RELATORIO}")


def main() -> int:
    opcoes = argparse.ArgumentParser(prog="python -m evals.resposta")
    opcoes.add_argument("--pasta", type=Path, default=PASTA, help="onde gravar o resultado")
    opcoes.add_argument("--relatorio", action="store_true", help="só refaz o relatório")
    args = opcoes.parse_args()
    if args.relatorio:
        escrever_relatorio()
        return 0
    arquivo = rodar(args.pasta)
    for linha in json.loads(arquivo.read_text("utf-8"))["linhas"]:
        print({k: v for k, v in linha.items() if k != "perguntas"})
        for x in linha["perguntas"]:
            print(
                f"  {x['id']} {x['situacao']:15} fontes {x['fontes_citadas']}/{x['fontes']} "
                f"tentativas {len(x['execucao']['problemas'])}"
            )
    print(f"Resultado em {arquivo}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
