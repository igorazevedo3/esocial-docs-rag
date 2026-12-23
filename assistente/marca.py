"""Ponto único de troca de marca, junto com as cores no topo do case.css, o .streamlit/config.toml e o logo.

Quem clonar troca aqui.
"""

from base64 import b64encode
from pathlib import Path

NOME = "eSocial Docs RAG"
EMPRESA = "IAMV Consulting"
ASSINATURA = f"Igor Vaz · {EMPRESA}"
SITE = "https://lp.iamv-consulting.com.br/"
LINKEDIN = "https://www.linkedin.com/in/igor-vaz/"
REPOSITORIO = "https://github.com/igorazevedo3/esocial-docs-rag"
LOGO = "data:image/png;base64," + b64encode((Path(__file__).parent / "logo-iamv.png").read_bytes()).decode()


def arquivo(caminho: str) -> str:
    return f"{REPOSITORIO}/blob/main/{caminho}"
