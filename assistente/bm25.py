"""Busca por palavra. Acha termos exatos, como {qtdHrsSem} e S-2206, que a busca por sentido pode perder."""

import re
import unicodedata

import bm25s
import Stemmer
from bm25s.stopwords import STOPWORDS_PORTUGUESE

# Uma "palavra" pode ser um evento (S-2206), um número de item ou data (10.4, 16/12/2026) ou um termo comum.
_PALAVRA = re.compile(r"s-\d{4}|\d+(?:[./]\d+)*|\w+")
_RADICAL = Stemmer.Stemmer("portuguese")
_COMUNS = frozenset(STOPWORDS_PORTUGUESE)


def palavras(texto: str) -> list[str]:
    """Separa, tira as palavras comuns e reduz ao radical: "jornadas" e "jornada" viram a mesma coisa.

    O acento sai depois do radical, para quem escreve "demissao" achar "demissão".
    """
    achadas = [p for p in _PALAVRA.findall(texto.lower()) if p not in _COMUNS]
    radicais = _RADICAL.stemWords(achadas)
    return [
        "".join(c for c in unicodedata.normalize("NFD", r) if not unicodedata.combining(c)) for r in radicais
    ]


class IndiceBM25:
    """Vive na memória e é refeito a partir do banco. Assim, não há um segundo índice para sincronizar."""

    def __init__(self, textos: dict[str, str]) -> None:
        self._ids = list(textos)
        self._indice = bm25s.BM25()
        self._indice.index([palavras(t) for t in textos.values()], show_progress=False)

    def buscar(self, pergunta: str, quantos: int) -> list[str]:
        """Só devolve trechos que têm ao menos uma das palavras."""
        termos = palavras(pergunta)
        if not termos:
            return []
        notas = self._indice.get_scores(termos)
        ordem = sorted(range(len(self._ids)), key=lambda i: (-notas[i], self._ids[i]))
        return [self._ids[i] for i in ordem[:quantos] if notas[i] > 0]
