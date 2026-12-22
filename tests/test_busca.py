"""BM25 e fusão. Não precisa de banco nem de internet."""

import pytest

from assistente.bm25 import IndiceBM25, palavras
from assistente.busca import fundir


def test_fusao_reproduz_o_exemplo_do_desenho() -> None:
    """A tabela está em docs/02-desenho.md."""
    resultado = fundir(["X", "Y", "Z"], ["Y", "W", "X"])
    assert [id_ for id_, _ in resultado] == ["Y", "X", "W", "Z"]
    assert [round(pontos, 4) for _, pontos in resultado] == [0.0325, 0.0323, 0.0161, 0.0159]


def test_fusao_de_uma_lista_mantem_a_ordem() -> None:
    assert [id_ for id_, _ in fundir(["c", "a", "b"], [])] == ["c", "a", "b"]


def test_palavras_preserva_codigos_e_numeros() -> None:
    assert palavras("S-2206, campo {qtdHrsSem}, item 10.4.") == [
        "s-2206",
        "camp",
        "qtdhrssem",
        "item",
        "10.4",
    ]
    assert palavras("em 16/12/2026") == ["16/12/2026"]


def test_palavras_ignora_acento_e_plural() -> None:
    assert palavras("jornadas") == palavras("jornada")
    assert palavras("demissão") == palavras("demissao")


@pytest.mark.parametrize("pergunta", ["{qtdHrsSem}", "qtdHrsSem", "QTDHRSSEM"])
def test_bm25_acha_o_termo_exato(pergunta: str) -> None:
    indice = IndiceBM25({"a": "Informe {qtdHrsSem} por semana.", "b": "Horas por semana.", "c": "S-2206"})
    assert indice.buscar(pergunta, 10) == ["a"]


def test_bm25_sem_palavra_util_nao_devolve_nada() -> None:
    indice = IndiceBM25({"a": "jornada", "b": "férias"})
    assert indice.buscar("o que é de", 10) == []
    assert indice.buscar("aviso", 10) == []
