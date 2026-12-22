"""O gabarito está completo e não mudou desde que foi congelado. Não precisa do PDF."""

from pathlib import Path

import pytest

from evals.gabarito import CASOS as CASOS_NAO_DITOS
from evals.gabarito import (
    DIA_A_DIA,
    carregar,
    carregar_reservadas,
    carregar_tudo,
    hash_atual,
    hash_esperado,
)

CASOS = carregar()


def test_gabarito_congelado() -> None:
    assert hash_atual() == hash_esperado()
    assert hash_atual(DIA_A_DIA) == hash_esperado("dia_a_dia_sha256")
    assert len(carregar_reservadas(DIA_A_DIA.with_name("reservado.yaml"))) == 16
    assert len({c["id"] for c in carregar_tudo()}) == 64
    assert hash_atual(CASOS_NAO_DITOS) == hash_esperado("casos_sha256")


def test_ids_unicos_e_quantidade() -> None:
    assert len({c["id"] for c in CASOS}) == len(CASOS) == 32


def test_so_perguntas_sem_resposta_ficam_sem_fonte() -> None:
    for caso in CASOS:
        assert ("fontes" in caso) == (caso["tipo"] != "sem_resposta"), caso["id"]
        assert caso.get("deve_conter") or caso["tipo"] == "sem_resposta", caso["id"]


def test_reservadas_trocadas_nao_rodam(tmp_path: Path) -> None:
    falso = tmp_path / "reservado.yaml"
    falso.write_text("- id: X01\n", encoding="utf-8")
    with pytest.raises(SystemExit, match="não é o que foi congelado"):
        carregar_reservadas(falso)
