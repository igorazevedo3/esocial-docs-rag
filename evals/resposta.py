"""Responde o gabarito de desenvolvimento e confere o que o código consegue conferir sozinho, sem juiz.

Uso:
  uv run --env-file .env python -m evals.resposta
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
from evals.gabarito import carregar_reservadas, carregar_tudo
from evals.metricas import percentil

EM_PARALELO = 4
RECUSAS = ("nao_encontrada", "versao_nao_coberta")
"""As duas formas certas de não responder: o manual não traz, ou não temos aquela versão dele."""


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
        "recusas_certas": sum(x["situacao"] in RECUSAS for x in sem_fonte),
        "erros": sum(x["situacao"] == "erro" for x in linhas),
        "fontes": sum(x["fontes"] for x in linhas),
        "fontes_citadas": sum(x["fontes_citadas"] for x in linhas),
        "buscas_extras": sum(bool(e["decisao"]) and not e["decisao"]["basta"] for e in execucoes),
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


def rodar(
    pasta: Path, configs: list[str], tipos: list[str] | None = None, reservadas: Path | None = None
) -> Path:
    conferir_chave()
    todos = carregar_reservadas(reservadas) if reservadas else carregar_tudo()
    casos = [c for c in todos if not tipos or c["tipo"] in tipos]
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
    for config in configs:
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


def main() -> int:
    opcoes = argparse.ArgumentParser(prog="python -m evals.resposta")
    opcoes.add_argument("--pasta", type=Path, default=PASTA, help="onde gravar o resultado")
    opcoes.add_argument("--configs", nargs="+", choices=CONFIGS, default=list(CONFIGS)[:3])
    opcoes.add_argument("--tipos", nargs="+", help="só estes tipos de pergunta, como dia_a_dia")
    opcoes.add_argument("--reservadas", type=Path, help="roda só as perguntas deste arquivo congelado")
    args = opcoes.parse_args()
    arquivo = rodar(args.pasta, args.configs, args.tipos, args.reservadas)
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
