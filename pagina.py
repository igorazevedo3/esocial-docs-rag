"""O ponto de entrada da página. Para abrir: uv run --env-file .env streamlit run pagina.py

O endereço principal apresenta o case. A conversa com o manual fica em /demo.
"""

import sys

import streamlit as st

import assistente

# O Streamlit Cloud troca os arquivos sem reiniciar o Python. Sem isto, a página nova usa o assistente antigo.
# O `bool` responde pela versão que ainda não tinha o `em_dia`.
if not getattr(assistente, "em_dia", bool)():
    for nome in [n for n in sys.modules if n.split(".")[0] == "assistente"]:
        sys.modules.pop(nome, None)

st.navigation(
    [
        st.Page("case.py", title="eSocial Docs RAG · IAMV Consulting", default=True),
        st.Page("demo.py", title="Pergunte ao manual do eSocial", url_path="demo"),
    ],
    position="hidden",
).run()
