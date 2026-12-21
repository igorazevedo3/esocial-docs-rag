"""Junta as peças: baixa o PDF, lê as linhas e monta os itens. Guarda as linhas para não reler o PDF."""

import hashlib
import json
from dataclasses import asdict
from pathlib import Path

from assistente import pdf
from assistente.fontes import FONTES, PASTA, Fonte, baixar
from assistente.itens import Item, Linha, montar_itens


def _cache(fonte: Fonte) -> Path:
    """O nome muda quando muda o PDF ou o código que o lê. Assim, nunca usamos uma leitura antiga."""
    chave = hashlib.sha256(fonte.sha256.encode() + Path(pdf.__file__).read_bytes()).hexdigest()[:12]
    return PASTA / f"linhas-{fonte.versao}-{chave}.jsonl"


def linhas_do_manual(versao: str) -> list[Linha]:
    fonte = FONTES[versao]
    baixar(fonte)
    cache = _cache(fonte)
    if cache.exists():
        return [Linha(**json.loads(x)) for x in cache.read_text("utf-8").splitlines()]
    linhas = pdf.ler_linhas(fonte.pdf)
    temporario = cache.with_suffix(".parcial")
    temporario.write_text(
        "\n".join(json.dumps(asdict(x), ensure_ascii=False) for x in linhas), encoding="utf-8"
    )
    temporario.replace(cache)
    return linhas


def itens_do_manual(versao: str) -> list[Item]:
    return montar_itens(linhas_do_manual(versao), versao)
