"""A chave da OpenAI de quem visita. Vale para uma pergunta e não é gravada em lugar nenhum."""

import re
from collections.abc import Iterator
from contextlib import contextmanager

import openai
from pydantic import BaseModel

from assistente import embeddings, llm

FORMATO = re.compile(r"sk-[A-Za-z0-9_-]{16,300}")
FORA_DO_FORMATO = "Essa chave não parece ser da OpenAI. Ela começa com sk-. Confira se copiou inteira."


def _motivo(erro: BaseException) -> str:
    if isinstance(erro, openai.AuthenticationError):
        return "A OpenAI recusou a chave. Confira se ela está inteira e ainda vale."
    if isinstance(erro, openai.PermissionDeniedError | openai.NotFoundError):
        return "Essa chave não tem permissão para usar os modelos do assistente."
    if isinstance(erro, openai.RateLimitError):
        return "A conta dessa chave está sem crédito ou no limite de uso da OpenAI."
    return f"A OpenAI não respondeu ({type(erro).__name__}). Tente de novo em instantes."


@contextmanager
def _sem_a_chave() -> Iterator[None]:
    """A OpenAI repete parte da chave na mensagem de erro. Daqui só sai o tipo da falha."""
    try:
        yield
    except (openai.OpenAIError, llm.FalhaLLM) as erro:
        origem = erro.__cause__ if isinstance(erro, llm.FalhaLLM) else erro
        if not isinstance(origem, openai.OpenAIError):
            raise
        raise llm.FalhaLLM(_motivo(origem)) from None


class DoVisitante:
    """O modelo e os embeddings, pagos pela chave de quem pergunta. Nunca usa a chave do ambiente."""

    def __init__(self, chave: str) -> None:
        if not FORMATO.fullmatch(chave):
            raise ValueError(FORA_DO_FORMATO)
        self._cliente = openai.OpenAI(api_key=chave, timeout=60, max_retries=2)

    def gerar(self, textos: list[str], modelo: str) -> list[list[float]]:
        with _sem_a_chave():
            return embeddings.gerar(textos, modelo, self._cliente)

    def perguntar(
        self, instrucao: str, mensagem: str, formato: type[BaseModel]
    ) -> tuple[BaseModel | None, llm.Uso]:
        with _sem_a_chave():
            return llm.perguntar(instrucao, mensagem, formato, self._cliente)
