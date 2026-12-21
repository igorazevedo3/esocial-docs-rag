"""O download só aceita o PDF que foi usado para escrever o gabarito. Não usa a internet."""

import hashlib

import pytest

from assistente.fontes import FONTES, Fonte, PdfDiferente, conferir


def test_recusa_pdf_diferente() -> None:
    with pytest.raises(PdfDiferente, match="13.2026"):
        conferir(FONTES["13.2026"], b"outro arquivo")


def test_aceita_pdf_igual() -> None:
    conteudo = b"arquivo certo"
    conferir(
        Fonte("x", "2026-01-01", "https://exemplo/x.pdf", hashlib.sha256(conteudo).hexdigest()), conteudo
    )


def test_link_abre_na_pagina() -> None:
    assert FONTES["13.2026"].link(239).endswith("13-2026.pdf#page=239")
