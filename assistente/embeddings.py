"""Transforma textos em vetores: listas de números em que sentidos parecidos ficam próximos."""

import os
from collections.abc import Callable
from functools import cache

from openai import OpenAI

MODELO = "text-embedding-3-small"

Gerador = Callable[[list[str], str], list[list[float]]]
"""Recebe os textos e o nome do modelo. Nos testes, é trocado por um que não usa a internet."""


class FaltaChave(Exception):
    pass


def conferir_chave() -> None:
    if not os.environ.get("OPENAI_API_KEY"):
        raise FaltaChave("Falta a OPENAI_API_KEY. Copie .env.example para .env e preencha a chave.")


@cache
def _cliente() -> OpenAI:
    conferir_chave()
    return OpenAI(timeout=60, max_retries=4)


def gerar(textos: list[str], modelo: str) -> list[list[float]]:
    resposta = _cliente().embeddings.create(model=modelo, input=textos)
    return [x.embedding for x in sorted(resposta.data, key=lambda x: x.index)]
