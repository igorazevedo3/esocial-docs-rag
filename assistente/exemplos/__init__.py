"""Respostas gravadas, para mostrar o assistente sem chave e sem banco.

São execuções de `evals/resultados/onda-6c/resposta-2026-12-22-2101.json`, sem edição.
Para gravar de novo (menos de US$ 0,01): uv run --env-file .env python -m assistente.exemplos
"""

import json
from functools import cache
from pathlib import Path
from typing import Any

PASTA = Path(__file__).parent
PERGUNTAS = {
    "acidente": "Até quando preciso comunicar um acidente de trabalho no eSocial?",
    "exame": "O empregado fez o exame médico periódico da empresa. Quando tenho que mandar isso?",
    "versoes": "O que mudou entre as versões 05.2025 e 13.2026 quando o S-2190 é enviado sem o grupo "
    "[infoRegCTPS]?",
    "jornada": "Admiti um empregado em 10/12/2026 com um único descanso semanal e usei o código 4 em "
    "{tpJornada}. Preciso enviar mais alguma coisa?",
    "multa": "Qual é o valor da multa por enviar a comunicação de acidente fora do prazo?",
}


@cache
def carregar() -> dict[str, dict[str, Any]]:
    return {nome: json.loads((PASTA / f"{nome}.json").read_text("utf-8")) for nome in PERGUNTAS}
