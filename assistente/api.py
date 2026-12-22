"""A API. Devolve o mesmo registro que o terminal e a página mostram.

Documentação para testar no navegador: http://localhost:8010/docs
"""

from typing import Annotated, Any, Literal

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, StringConstraints

from assistente import exemplos, servico

MAXIMO_DE_LETRAS = 1000

app = FastAPI(title="Assistente do Manual do eSocial")


class Pergunta(BaseModel):
    pergunta: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=MAXIMO_DE_LETRAS)
    ]
    versao: Literal["05.2025", "13.2026"] | None = None
    """Sem ela, vale a citada na pergunta ou a mais nova."""


@app.post("/perguntar")
def perguntar(pedido: Pergunta) -> dict[str, Any]:
    """Responde com citações. Cada chamada usa a sua chave da OpenAI."""
    try:
        execucao = servico.responder(pedido.pergunta, versao=pedido.versao)
    except servico.Indisponivel as erro:
        raise HTTPException(503, str(erro)) from erro
    if execucao["erro"]:
        raise HTTPException(502, execucao["erro"])
    return execucao


@app.get("/exemplos")
def listar() -> dict[str, str]:
    """As perguntas com resposta gravada."""
    return exemplos.PERGUNTAS


@app.get("/exemplos/{nome}")
def exemplo(nome: str) -> dict[str, Any]:
    """Uma resposta gravada. Não usa a chave nem o banco."""
    if nome not in exemplos.PERGUNTAS:
        raise HTTPException(404, "Não tenho esse exemplo.")
    return exemplos.carregar()[nome]
