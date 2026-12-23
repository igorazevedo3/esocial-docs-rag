FROM python:3.12-slim
COPY --from=ghcr.io/astral-sh/uv:0.12.16 /uv /usr/local/bin/uv
WORKDIR /app
ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy PATH="/app/.venv/bin:$PATH"
COPY pyproject.toml uv.lock ./
RUN uv sync --frozen --no-dev
COPY assistente ./assistente
COPY .streamlit ./.streamlit
COPY pagina.py case.py demo.py ./
RUN useradd --create-home app && mkdir dados && chown app dados
USER app
ENTRYPOINT ["python", "-m", "assistente"]
