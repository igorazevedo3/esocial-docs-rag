"""A busca, com a posição de cada trecho em cada etapa. É essa posição que permite achar onde ela errou."""

from dataclasses import dataclass

from assistente import banco
from assistente.bm25 import IndiceBM25
from assistente.embeddings import MODELO, Gerador
from assistente.trechos import Trecho

MODOS = ("vetorial", "bm25", "hibrida")
CANDIDATOS = 50
"""Quantos trechos cada busca entrega para a fusão."""
K_RRF = 60


class IndiceIncompleto(Exception):
    pass


@dataclass(frozen=True)
class Resultado:
    trecho: Trecho
    posicao: int
    vetorial: int | None
    bm25: int | None


def fundir(*listas: list[str], k: int = K_RRF) -> list[tuple[str, float]]:
    """RRF: cada lista dá 1 / (k + posição) para o trecho, e os pontos se somam.

    Usa só a posição, porque as notas das buscas têm escalas diferentes. Empate: fica quem veio primeiro.
    """
    pontos: dict[str, float] = {}
    for lista in listas:
        for posicao, id_ in enumerate(lista, 1):
            pontos[id_] = pontos.get(id_, 0) + 1 / (k + posicao)
    return sorted(pontos.items(), key=lambda par: -par[1])


class Buscador:
    """Busca em uma versão do manual e em um tipo de corte. Nunca mistura versões."""

    def __init__(
        self, conexao: banco.Conexao, versao: str, chunking: str, gerar: Gerador, modelo: str = MODELO
    ) -> None:
        self._conexao, self._versao, self._chunking = conexao, versao, chunking
        self._gerar, self._modelo = gerar, modelo
        self._trechos = banco.ler_trechos(conexao, versao, chunking)
        if not self._trechos:
            raise IndiceIncompleto(f"A versão {versao} não está no banco. Rode antes o comando indexar.")
        self._bm25 = IndiceBM25({id_: t.texto_da_busca for id_, t in self._trechos.items()})

    def _vetorial(self, pergunta: str) -> list[str]:
        faltam = banco.sem_vetor(self._conexao, self._versao, self._chunking, self._modelo)
        if faltam:
            raise IndiceIncompleto(f"{len(faltam)} trechos ainda não têm vetor. Rode de novo o indexar.")
        [vetor] = self._gerar([pergunta], self._modelo)
        return banco.mais_parecidos(
            self._conexao, self._versao, self._chunking, self._modelo, vetor, CANDIDATOS
        )

    def buscar(self, pergunta: str, modo: str = "hibrida", quantos: int = 20) -> list[Resultado]:
        if modo not in MODOS:
            raise ValueError(f"Modo desconhecido: {modo}")
        vetorial = self._vetorial(pergunta) if modo != "bm25" else []
        bm25 = self._bm25.buscar(pergunta, CANDIDATOS) if modo != "vetorial" else []
        na_vetorial = {id_: i for i, id_ in enumerate(vetorial, 1)}
        no_bm25 = {id_: i for i, id_ in enumerate(bm25, 1)}
        return [
            Resultado(self._trechos[id_], posicao, na_vetorial.get(id_), no_bm25.get(id_))
            for posicao, (id_, _) in enumerate(fundir(vetorial, bm25)[:quantos], 1)
        ]
