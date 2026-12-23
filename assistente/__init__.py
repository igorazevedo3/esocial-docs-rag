"""Assistente do Manual do eSocial."""

from pathlib import Path


def _carimbo() -> dict[str, int]:
    return {a.name: a.stat().st_mtime_ns for a in Path(__file__).parent.glob("*.py")}


_AO_CARREGAR = _carimbo()


def em_dia() -> bool:
    """Diz se o código na memória ainda é o que está no disco."""
    return _carimbo() == _AO_CARREGAR
