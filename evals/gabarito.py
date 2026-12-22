"""Lê o gabarito e confere se ele não mudou desde que foi congelado."""

import hashlib
import json
from pathlib import Path
from typing import Any

import yaml

PASTA = Path(__file__).parent
DESENVOLVIMENTO = PASTA / "gabarito" / "desenvolvimento.yaml"
DIA_A_DIA = PASTA / "gabarito" / "dia-a-dia.yaml"
RESERVADO = PASTA / "gabarito" / "reservado.yaml"
CASOS = PASTA / "gabarito" / "casos.yaml"
MANIFESTO = PASTA / "manifesto.json"


def carregar(caminho: Path = DESENVOLVIMENTO) -> list[dict[str, Any]]:
    casos: list[dict[str, Any]] = yaml.safe_load(caminho.read_text("utf-8"))
    return casos


def carregar_tudo() -> list[dict[str, Any]]:
    """32 originais, 10 do dia a dia, 16 da prova final, já usadas, e 6 em que falta dizer o caso."""
    return [c for arquivo in (DESENVOLVIMENTO, DIA_A_DIA, RESERVADO, CASOS) for c in carregar(arquivo)]


def carregar_reservadas(caminho: Path) -> list[dict[str, Any]]:
    """As 16 perguntas do lançamento. Só abre o arquivo se for o mesmo que foi congelado antes do código."""
    if hash_atual(caminho) != hash_esperado("reservado_sha256"):
        raise SystemExit("O arquivo das reservadas não é o que foi congelado. Nada foi executado.")
    return carregar(caminho)


def hash_esperado(chave: str = "desenvolvimento_sha256") -> str:
    return str(json.loads(MANIFESTO.read_text("utf-8"))[chave])


def hash_atual(caminho: Path = DESENVOLVIMENTO) -> str:
    return hashlib.sha256(caminho.read_bytes()).hexdigest()
