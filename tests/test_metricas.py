"""Cada resultado esperado foi calculado à mão, e a conta está no comentário."""

import pytest

from evals.metricas import cabem, culpada, percentil, recall, rr


def test_recall_de_uma_fonte() -> None:
    assert recall([3], 5) == 1.0  # 3 <= 5
    assert recall([6], 5) == 0.0  # 6 > 5
    assert recall([None], 20) == 0.0


def test_recall_de_duas_fontes_conta_a_parte_encontrada() -> None:
    assert recall([2, 9], 5) == 0.5  # só a 1ª entre as 5: 1 de 2
    assert recall([2, 9], 20) == 1.0  # as duas entre as 20
    assert recall([None, 4], 5) == 0.5


def test_rr_usa_a_primeira_fonte_encontrada() -> None:
    assert rr([1]) == 1.0  # 1/1
    assert rr([4]) == 0.25  # 1/4
    assert rr([9, 3]) == pytest.approx(1 / 3)  # a melhor posição é 3
    assert rr([None]) == 0.0
    assert rr([21]) == 0.0  # fora dos 20


def test_mrr_de_tres_perguntas() -> None:
    # (1/1 + 1/2 + 0) / 3 = 0,5
    assert sum(rr(p) for p in ([1], [2, None], [None])) / 3 == 0.5


def test_cabem_no_limite_de_tokens() -> None:
    assert cabem([800, 800, 800], 2000) == 2  # 800 + 800 = 1600; + 800 = 2400 passa
    assert cabem([500, 500, 1000], 2000) == 3  # exatamente 2000 cabe
    assert cabem([2500, 100], 2000) == 1  # o primeiro sempre entra
    assert cabem([100, 100], 2000) == 2


def test_etapa_culpada() -> None:
    assert culpada(3, True) is None
    assert culpada(None, False) == "leitura"
    assert culpada(None, True) == "busca"
    assert culpada(12, True) == "ordenação"


def test_percentil() -> None:
    tempos = [float(t) for t in range(1, 21)]
    assert percentil(tempos, 50) == 10.0  # 20 x 0,5 = 10º menor
    assert percentil(tempos, 95) == 19.0  # 20 x 0,95 = 19º menor
    assert percentil([7.0], 95) == 7.0


def test_melhor_busca_desempata_pela_latencia() -> None:
    from evals.relatorio_busca import melhor

    linhas = [
        {"id": "a", "fontes_entre_5": 30, "latencia_p50_s": 5.0},
        {"id": "b", "fontes_entre_5": 28, "latencia_p50_s": 0.2},  # 2 a menos: empate, e é mais rápida
        {"id": "c", "fontes_entre_5": 27, "latencia_p50_s": 0.1},  # 3 a menos: perde
    ]
    assert melhor(linhas)["id"] == "b"
    assert melhor(linhas[:1] + linhas[2:])["id"] == "a"
