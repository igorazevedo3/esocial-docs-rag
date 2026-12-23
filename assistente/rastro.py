"""Grava o diagnóstico de cada pergunta em arquivo. Com as chaves do Langfuse, manda também para lá."""

import json
import os
from collections.abc import Iterator
from contextlib import contextmanager
from contextvars import ContextVar
from pathlib import Path
from typing import Any, Protocol

from assistente.fontes import PASTA

ARQUIVO = PASTA / "execucoes.jsonl"
_pausado = ContextVar("pausado", default=False)


class Etapa(Protocol):
    def update(self, **campos: Any) -> Any: ...


class _Nada:
    def update(self, **campos: Any) -> None:
        pass


@contextmanager
def pausado(sim: bool) -> Iterator[None]:
    """Com a chave do visitante, a pergunta dele não vai para o Langfuse de quem publicou a página."""
    antes = _pausado.set(sim)
    try:
        yield
    finally:
        _pausado.reset(antes)


def ligado() -> bool:
    if _pausado.get():
        return False
    return bool(os.environ.get("LANGFUSE_PUBLIC_KEY") and os.environ.get("LANGFUSE_SECRET_KEY"))


@contextmanager
def etapa(nome: str, tipo: str = "span", **campos: Any) -> Iterator[Etapa]:
    """Uma etapa no Langfuse, dentro da etapa que estiver aberta. Sem as chaves, não faz nada."""
    if not ligado():
        yield _Nada()
        return
    from langfuse import get_client

    with get_client().start_as_current_observation(name=nome, as_type=tipo, **campos) as aberta:  # type: ignore[call-overload]
        yield aberta


def enviar() -> None:
    if ligado():
        from langfuse import get_client

        get_client().flush()


def gravar(execucao: dict[str, Any], arquivo: Path = ARQUIVO) -> None:
    arquivo.parent.mkdir(parents=True, exist_ok=True)
    with arquivo.open("a", encoding="utf-8") as aberto:
        aberto.write(json.dumps(execucao, ensure_ascii=False) + "\n")
