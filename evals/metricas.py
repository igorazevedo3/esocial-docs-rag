"""As contas da avaliação da busca. Ficam separadas para os testes conferirem cada uma à mão.

Em todas, a posição de uma fonte é o lugar do primeiro trecho que contém a frase do gabarito. None quer dizer
que nenhum trecho devolvido a contém.
"""

import math
from collections.abc import Sequence

Posicoes = Sequence[int | None]


def recall(posicoes: Posicoes, k: int) -> float:
    """Que parte das fontes da pergunta aparece entre os k primeiros. Uma de duas vale 0,5."""
    return sum(p is not None and p <= k for p in posicoes) / len(posicoes)


def rr(posicoes: Posicoes, k: int = 20) -> float:
    """1 / posição da primeira fonte encontrada. O MRR é a média disto entre as perguntas."""
    achadas = [p for p in posicoes if p is not None and p <= k]
    return 1 / min(achadas) if achadas else 0.0


def cabem(tamanhos: Sequence[int], limite: int) -> int:
    """Quantos trechos, a partir do primeiro, cabem no limite de tokens. O primeiro sempre entra."""
    total = 0
    for quantos, tamanho in enumerate(tamanhos):
        total += tamanho
        if total > limite:
            return max(quantos, 1)
    return len(tamanhos)


def culpada(posicao: int | None, existe_no_indice: bool, k: int = 5) -> str | None:
    """Em que etapa a fonte se perdeu, ou None se chegou aos k primeiros.

    - leitura: nenhum trecho do índice contém a frase. A falha veio antes da busca.
    - busca: a frase existe no índice, mas nenhuma das buscas trouxe o trecho.
    - ordenação: alguma busca trouxe, mas a fusão ou o reranker o deixou fora dos k primeiros.
    """
    if posicao is not None and posicao <= k:
        return None
    if not existe_no_indice:
        return "leitura"
    return "busca" if posicao is None else "ordenação"


def percentil(valores: Sequence[float], p: float) -> float:
    """Percentil pelo valor mais próximo: o p95 de 20 tempos é o 19º menor."""
    ordenados = sorted(valores)
    posicao = math.ceil(len(ordenados) * p / 100)
    return ordenados[max(posicao, 1) - 1]
