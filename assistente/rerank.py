"""Rerankers: releem os melhores candidatos da busca e os põem em nova ordem.

Rodam na CPU, sem chave. Precisam do modo completo: uv sync --extra completo
"""

import os
from pathlib import Path
from typing import Any, Protocol

import numpy as np

from assistente.fontes import PASTA
from assistente.trechos import Trecho

MODELOS = PASTA / "modelos"
THREADS = max(1, (os.cpu_count() or 2) - 1)
"""Deixa um núcleo livre para o resto da máquina."""


class FaltaModoCompleto(Exception):
    pass


class Reordenador(Protocol):
    nome: str

    def preparar(self, trechos: list[Trecho]) -> None:
        """Trabalho que pode ser feito antes da pergunta. Não conta como espera de quem pergunta."""

    def pontuar(self, pergunta: str, trechos: list[Trecho]) -> list[float]: ...


def _fastembed() -> Any:
    try:
        import fastembed
    except ImportError as erro:
        raise FaltaModoCompleto(
            "Os rerankers precisam do modo completo, que roda fora do Docker: uv sync --extra completo"
        ) from erro
    return fastembed


class LateOn:
    """Late interaction: guarda um vetor por palavra do trecho e compara palavra com palavra na pergunta.

    Os vetores dos trechos ficam em disco depois de calculados uma vez. Cada trecho é calculado na primeira
    vez em que aparece entre os candidatos, e não na indexação, para não gastar 40 minutos de CPU em trechos
    que nenhuma pergunta traz.
    """

    nome = "mlateon"

    def __init__(self, threads: int = THREADS, pasta: Path = PASTA / "mlateon") -> None:
        self._modelo = _fastembed().LateInteractionTextEmbedding(
            "lightonai/mLateOn", cache_dir=str(MODELOS), threads=threads
        )
        self._pasta = pasta
        self._pasta.mkdir(parents=True, exist_ok=True)

    def _arquivo(self, trecho: Trecho) -> Path:
        return self._pasta / f"{trecho.id}.npy"

    def preparar(self, trechos: list[Trecho]) -> None:
        faltam = [t for t in trechos if not self._arquivo(t).exists()]
        if not faltam:
            return
        vetores = self._modelo.embed([t.texto_da_busca for t in faltam], batch_size=4)
        for trecho, vetor in zip(faltam, vetores, strict=True):
            np.save(self._arquivo(trecho), np.asarray(vetor, dtype=np.float16))

    def pontuar(self, pergunta: str, trechos: list[Trecho]) -> list[float]:
        self.preparar(trechos)
        consulta = np.asarray(next(iter(self._modelo.query_embed(pergunta))), dtype=np.float32)
        # Para cada palavra da pergunta, a palavra mais parecida do trecho. A nota é a soma (MaxSim).
        return [
            float((consulta @ np.load(self._arquivo(t)).astype(np.float32).T).max(1).sum()) for t in trechos
        ]


class Bge:
    """Cross-encoder: lê a pergunta e o trecho juntos. Não há o que preparar antes."""

    nome = "bge"

    def __init__(self, threads: int = THREADS) -> None:
        _fastembed()
        from fastembed.rerank.cross_encoder import TextCrossEncoder

        self._modelo = TextCrossEncoder(
            "BAAI/bge-reranker-v2-m3-int8", cache_dir=str(MODELOS), threads=threads
        )

    def preparar(self, trechos: list[Trecho]) -> None:
        return None

    def pontuar(self, pergunta: str, trechos: list[Trecho]) -> list[float]:
        return [float(n) for n in self._modelo.rerank(pergunta, [t.texto_da_busca for t in trechos])]


RERANKERS = {"mlateon": LateOn, "bge": Bge}
