"""Lê o PDF e devolve as linhas, com o negrito e as tabelas marcados."""

import os
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
from typing import Any

import pdfplumber

from assistente.itens import Linha

_PAGINAS_POR_LOTE = 20


def _negrito_inicial(letras: list[dict[str, Any]]) -> int:
    """Pontuação sem negrito não interrompe a contagem: nos títulos do manual, o travessão sai sem negrito."""
    total = 0
    for letra in letras:
        if not letra["text"].strip():
            continue
        if letra["text"].isalnum() and "Bold" not in letra["fontname"]:
            break
        total += 1
    return total


def _linhas_da_tabela(tabela: Any) -> list[str]:
    linhas = []
    for celulas in tabela.extract():
        textos = [" ".join(c.split()) for c in celulas if c and c.strip()]
        if textos:
            linhas.append(" | ".join(textos))
    return linhas


def _ler_pagina(pagina: Any) -> list[Linha]:
    numero: int = pagina.page_number
    # Um quadro com uma coluna só é texto em destaque, e não uma tabela.
    tabelas = [
        t for t in pagina.find_tables() if max(sum(c is not None for c in r.cells) for r in t.rows) > 1
    ]
    posicionadas = [
        (t.bbox[1], Linha(numero, texto, tabela=True)) for t in tabelas for texto in _linhas_da_tabela(t)
    ]
    for linha in pagina.extract_text_lines(return_chars=True):
        meio = (linha["top"] + linha["bottom"]) / 2
        if any(t.bbox[1] <= meio <= t.bbox[3] for t in tabelas):
            continue
        texto = " ".join(linha["text"].split())
        posicionadas.append((linha["top"], Linha(numero, texto, _negrito_inicial(linha["chars"]))))
    return [linha for _, linha in sorted(posicionadas, key=lambda x: x[0])]


def _ler_lote(caminho: Path, inicio: int, fim: int) -> list[Linha]:
    with pdfplumber.open(caminho) as pdf:
        return [linha for pagina in pdf.pages[inicio:fim] for linha in _ler_pagina(pagina)]


def ler_linhas(caminho: Path) -> list[Linha]:
    with pdfplumber.open(caminho) as pdf:
        total = len(pdf.pages)
    inicios = range(0, total, _PAGINAS_POR_LOTE)
    with ProcessPoolExecutor(max_workers=min(4, os.cpu_count() or 1)) as executor:
        lotes = [executor.submit(_ler_lote, caminho, i, i + _PAGINAS_POR_LOTE) for i in inicios]
        return [linha for lote in lotes for linha in lote.result()]
