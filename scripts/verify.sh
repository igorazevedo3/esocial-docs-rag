#!/bin/sh
# Checagem única do projeto: formato, lint, tipos e testes. Não chama o LLM.
set -eu
cd "$(dirname "$0")/.."
unset OPENAI_API_KEY
export PYTHONDONTWRITEBYTECODE=1
uv run --frozen ruff format --check .
uv run --frozen ruff check .
uv run --frozen mypy
exec uv run --frozen python -m pytest -q "$@"
