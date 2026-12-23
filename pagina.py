"""O ponto de entrada da página. Para abrir: uv run --env-file .env streamlit run pagina.py

O endereço principal apresenta o case. A conversa com o manual fica em /demo.
"""

import streamlit as st

st.navigation(
    [
        st.Page("case.py", title="eSocial Docs RAG · IAMV Consulting", default=True),
        st.Page("demo.py", title="Pergunte ao manual do eSocial", url_path="demo"),
    ],
    position="hidden",
).run()
