"""Fala com o modelo que escreve a resposta. Registra tokens, custo e tempo de cada chamada."""

import time
from collections.abc import Callable
from dataclasses import dataclass
from typing import Final

from openai import OpenAI, OpenAIError
from pydantic import BaseModel, ValidationError

from assistente.embeddings import cliente

MODELO = "gpt-6-luna"
ESFORCO: Final = "low"
MAXIMO_DE_TOKENS = 8000
PRECO_ENTRADA, PRECO_EM_CACHE, PRECO_SAIDA = 0.10, 0.01, 0.50
"""US$ por milhão de tokens, conferido em 22/12/2026. A saída inclui o raciocínio."""


class FalhaLLM(Exception):
    pass


@dataclass(frozen=True)
class Uso:
    modelo: str
    entrada: int
    em_cache: int
    saida: int
    segundos: float

    @property
    def custo_usd(self) -> float:
        nova = self.entrada - self.em_cache
        total = nova * PRECO_ENTRADA + self.em_cache * PRECO_EM_CACHE + self.saida * PRECO_SAIDA
        return total / 1e6


Modelo = Callable[[str, str, type[BaseModel]], tuple[BaseModel | None, Uso]]
"""Recebe a instrução, a mensagem e o formato. Devolve None quando a resposta veio incompleta ou recusada."""


def perguntar(
    instrucao: str, mensagem: str, formato: type[BaseModel], por: OpenAI | None = None
) -> tuple[BaseModel | None, Uso]:
    """`por` é o cliente de quem paga. Sem ele, vale a chave do ambiente."""
    inicio = time.perf_counter()
    try:
        resposta = (por or cliente()).responses.parse(
            model=MODELO,
            instructions=instrucao,
            input=mensagem,
            text_format=formato,
            reasoning={"effort": ESFORCO},
            max_output_tokens=MAXIMO_DE_TOKENS,
            store=False,
        )
    except ValidationError as erro:
        raise FalhaLLM("O modelo devolveu uma resposta cortada ou fora do formato. Tente de novo.") from erro
    except OpenAIError as erro:
        raise FalhaLLM(
            f"O modelo não respondeu ({type(erro).__name__}). Tente de novo em instantes."
        ) from erro
    uso = resposta.usage
    assert uso is not None
    em_cache = uso.input_tokens_details.cached_tokens if uso.input_tokens_details else 0
    gasto = Uso(MODELO, uso.input_tokens, em_cache, uso.output_tokens, time.perf_counter() - inicio)
    completa = resposta.status == "completed"
    return (resposta.output_parsed if completa else None), gasto
