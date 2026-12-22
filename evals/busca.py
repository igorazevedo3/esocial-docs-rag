"""Mede a busca com o gabarito de desenvolvimento e grava o resultado de cada configuração.

Uso:
  uv run --env-file .env python -m evals.busca embeddings   # 3-small x 3-large
  uv run --env-file .env python -m evals.busca matriz       # as 10 linhas, com o embedding escolhido
"""

import argparse
import gc
import json
import os
import platform
import subprocess
import sys
import time
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

import tiktoken

from assistente import banco
from assistente.busca import Buscador
from assistente.embeddings import gerar
from assistente.rerank import RERANKERS, THREADS, Reordenador
from evals.gabarito import carregar
from evals.metricas import cabem, culpada, percentil, recall, rr

PASTA = Path("evals/resultados")
PRECO = {"text-embedding-3-small": 0.02, "text-embedding-3-large": 0.13}
"""US$ por milhão de tokens, conferido em 21/12/2026."""
LIMITE_TOKENS = 2000
_TOKENS = tiktoken.get_encoding("cl100k_base")


@dataclass(frozen=True)
class Config:
    chunking: str
    modo: str
    modelo: str
    reranker: str | None = None

    @property
    def nome(self) -> str:
        partes = [self.chunking, self.modo, self.reranker, self.modelo.removeprefix("text-embedding-")]
        return " · ".join(p for p in partes if p)


def _compacto(texto: str) -> str:
    return "".join(texto.split())


class Embeddings:
    """Guarda o vetor e o tempo de cada pergunta, para todas as linhas usarem os mesmos."""

    def __init__(self) -> None:
        self._guardados: dict[tuple[str, str], tuple[list[float], float]] = {}

    def gerar(self, textos: list[str], modelo: str) -> list[list[float]]:
        [texto] = textos
        if (modelo, texto) not in self._guardados:
            inicio = time.perf_counter()
            [vetor] = gerar([texto], modelo)
            self._guardados[(modelo, texto)] = (vetor, time.perf_counter() - inicio)
        return [self._guardados[(modelo, texto)][0]]

    def segundos(self, texto: str, modelo: str) -> float:
        return self._guardados[(modelo, texto)][1]


def avaliar_pergunta(
    caso: dict[str, Any],
    config: Config,
    buscadores: dict[str, Buscador],
    embeddings: Embeddings,
    reordenador: Reordenador | None,
) -> dict[str, Any]:
    resultados, latencia, preparo = {}, 0.0, 0.0
    for versao in sorted({f["versao"] for f in caso["fontes"]}):
        buscador = buscadores[versao]
        resultados[versao] = buscador.buscar(caso["pergunta"], config.modo, 100, reordenador)
        tempos = buscador.tempos
        latencia += tempos["busca"] + tempos.get("reranker", 0)
        preparo += tempos.get("preparo", 0)
        if config.modo != "bm25":
            latencia += embeddings.segundos(caso["pergunta"], config.modelo)
    fontes = []
    for fonte in caso["fontes"]:
        frase, lista = _compacto(fonte["trecho"]), resultados[fonte["versao"]]
        posicao = next((r.posicao for r in lista if frase in _compacto(r.trecho.texto)), None)
        no_indice = any(frase in _compacto(t.texto) for t in buscadores[fonte["versao"]].trechos().values())
        cabe = cabem([len(_TOKENS.encode(r.trecho.texto_da_busca)) for r in lista], LIMITE_TOKENS)
        fontes.append(
            {
                "versao": fonte["versao"],
                "secao": fonte["secao"],
                "item": fonte["item"],
                "posicao": posicao,
                "no_limite_de_tokens": posicao is not None and posicao <= cabe,
                "culpada": culpada(posicao, no_indice),
            }
        )
    posicoes = [f["posicao"] for f in fontes]
    tokens = len(_TOKENS.encode(caso["pergunta"])) * len(resultados) if config.modo != "bm25" else 0
    return {
        "id": caso["id"],
        "tipo": caso["tipo"],
        "fontes": fontes,
        "recall@5": recall(posicoes, 5),
        "recall@20": recall(posicoes, 20),
        "rr": rr(posicoes),
        "recall@2000_tokens": sum(f["no_limite_de_tokens"] for f in fontes) / len(fontes),
        "latencia_s": latencia,
        "preparo_s": preparo,
        "custo_usd": tokens * PRECO[config.modelo] / 1e6,
    }


def resumir(perguntas: list[dict[str, Any]]) -> dict[str, Any]:
    def media(chave: str) -> float:
        return float(sum(p[chave] for p in perguntas) / len(perguntas))

    latencias = [p["latencia_s"] for p in perguntas]
    fontes = [f for p in perguntas for f in p["fontes"]]
    return {
        "recall@5": media("recall@5"),
        "recall@20": media("recall@20"),
        "mrr": media("rr"),
        "recall@2000_tokens": media("recall@2000_tokens"),
        "fontes_entre_5": sum(f["culpada"] is None for f in fontes),
        "fontes": len(fontes),
        "perdidas": {e: sum(f["culpada"] == e for f in fontes) for e in ("leitura", "busca", "ordenação")},
        "latencia_p50_s": percentil(latencias, 50),
        "latencia_p95_s": percentil(latencias, 95),
        "custo_medio_usd": media("custo_usd"),
    }


def rodar(configs: list[Config], etapa: str) -> Path:
    casos = [c for c in carregar() if c.get("fontes")]
    embeddings = Embeddings()
    linhas = []
    with banco.conectar() as conexao:
        # Agrupa por reranker para carregar um modelo de cada vez.
        for nome_reranker in dict.fromkeys(c.reranker for c in configs):
            reordenador: Reordenador | None = RERANKERS[nome_reranker]() if nome_reranker else None
            for config in [c for c in configs if c.reranker == nome_reranker]:
                buscadores = {
                    v: Buscador(conexao, v, config.chunking, embeddings.gerar, config.modelo)
                    for v in ("05.2025", "13.2026")
                }
                if reordenador:
                    aquecimento = next(iter(buscadores["13.2026"].trechos().values()))
                    reordenador.pontuar("aquecimento", [aquecimento])
                inicio = time.perf_counter()
                perguntas = [avaliar_pergunta(c, config, buscadores, embeddings, reordenador) for c in casos]
                resumo = resumir(perguntas)
                linhas.append(
                    {"config": asdict(config), "nome": config.nome, **resumo, "perguntas": perguntas}
                )
                print(
                    f"{config.nome}: recall@5 {resumo['recall@5']:.2f}, MRR {resumo['mrr']:.2f}, "
                    f"p50 {resumo['latencia_p50_s']:.2f}s ({time.perf_counter() - inicio:.0f}s no total)",
                    flush=True,
                )
            del reordenador
            gc.collect()
    commit = subprocess.run(["git", "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()
    pendente = subprocess.run(["git", "status", "--porcelain"], capture_output=True, text=True).stdout.strip()
    agora = datetime.now(UTC)
    saida = {
        "etapa": etapa,
        "data": agora.isoformat(timespec="seconds"),
        "commit": commit,
        "codigo_sem_commit": bool(pendente),
        "maquina": {"cpus": os.cpu_count(), "sistema": platform.platform(), "threads_reranker": THREADS},
        "perguntas": len(casos),
        "linhas": linhas,
    }
    PASTA.mkdir(parents=True, exist_ok=True)
    arquivo = PASTA / f"busca-{etapa}-{agora:%Y-%m-%d}.json"
    arquivo.write_text(json.dumps(saida, ensure_ascii=False, indent=1), encoding="utf-8")
    return arquivo


def escolher_embedding(arquivo: Path) -> str:
    """Regra escrita em docs/decisoes.md antes da medição."""
    linhas = json.loads(arquivo.read_text("utf-8"))["linhas"]
    pontos = {
        modelo: sum(
            linha["fontes_entre_5"]
            for linha in linhas
            if linha["config"]["modelo"] == modelo and linha["config"]["modo"] == "vetorial"
        )
        for modelo in PRECO
    }
    pequeno, grande = pontos["text-embedding-3-small"], pontos["text-embedding-3-large"]
    return "text-embedding-3-large" if grande - pequeno > 2 else "text-embedding-3-small"


def main() -> int:
    opcoes = argparse.ArgumentParser(prog="python -m evals.busca")
    opcoes.add_argument("etapa", choices=["embeddings", "matriz"])
    opcoes.add_argument(
        "--modelo", choices=PRECO, help="só na matriz. Padrão: o escolhido na etapa embeddings"
    )
    args = opcoes.parse_args()
    if args.etapa == "embeddings":
        configs = [
            Config(ch, m, mod) for mod in PRECO for ch in ("tamanho", "item") for m in ("vetorial", "hibrida")
        ]
        arquivo = rodar(configs, "embeddings")
        print(f"Embedding escolhido: {escolher_embedding(arquivo)}")
    else:
        modelo = args.modelo or escolher_embedding(max(PASTA.glob("busca-embeddings-*.json")))
        configs = [
            Config(ch, modo, modelo, rer)
            for rer in (None, "mlateon", "bge")
            for ch in ("tamanho", "item")
            for modo in (("vetorial", "bm25", "hibrida") if rer is None else ("hibrida",))
        ]
        arquivo = rodar(configs, "matriz")
    print(f"Resultado em {arquivo}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
