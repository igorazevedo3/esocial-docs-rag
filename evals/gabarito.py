"""Lê o gabarito e confere se ele não mudou desde que foi congelado."""

import hashlib
import json
from pathlib import Path
from typing import Any

import yaml

PASTA = Path(__file__).parent
DESENVOLVIMENTO = PASTA / "gabarito" / "desenvolvimento.yaml"
MANIFESTO = PASTA / "manifesto.json"


def carregar(caminho: Path = DESENVOLVIMENTO) -> list[dict[str, Any]]:
    casos: list[dict[str, Any]] = yaml.safe_load(caminho.read_text("utf-8"))
    return casos


def hash_esperado() -> str:
    return str(json.loads(MANIFESTO.read_text("utf-8"))["desenvolvimento_sha256"])


def hash_atual() -> str:
    return hashlib.sha256(DESENVOLVIMENTO.read_bytes()).hexdigest()
