"""A apresentação do case, no endereço principal. Os textos ficam em assistente/textos_case.py."""

from html import escape
from pathlib import Path

import streamlit as st

from assistente import exemplos, marca, publico
from assistente.apresentacao import onde
from assistente.textos_case import TEXTOS, Textos

DEMO = "demo.py"


def bloco(titulo: str, texto: str, nivel: int = 2) -> str:
    return f"<h{nivel}>{titulo}</h{nivel}><p>{texto}</p>"


def externo(endereco: str, texto: str, classe: str = "") -> str:
    return f'<a class="{classe}" href="{escape(endereco)}" target="_blank" rel="noopener">{texto}</a>'


def prova(t: Textos, idioma: str) -> str:
    """Sai do exemplo gravado, e não de um texto escrito à mão."""
    execucao = exemplos.carregar()["acidente"]
    resposta = execucao["resposta"]
    citacao = resposta["citacoes"][0]
    ano, mes, dia = execucao["data"][:10].split("-")
    data = f"{dia}/{mes}/{ano}" if idioma == "pt" else f"{ano}-{mes}-{dia}"
    traducao = f'<p class="apoio" lang="en">{t.traducao}</p>' if t.traducao else ""
    return (
        f'<div class="lp prova"><h2>{t.prova}</h2><div lang="pt-BR">'
        f'<p class="pergunta-do-case">{escape(execucao["pergunta"])}</p></div>{traducao}'
        f'<div lang="pt-BR"><p>{escape(resposta["afirmacoes"][0]["texto"])}</p>'
        f"<blockquote>“{escape(citacao['frase'])}”<cite>{escape(onde(citacao))}</cite></blockquote></div>"
        f'<p class="apoio">{t.fonte.format(data=data)}</p></div>'
    )


idioma = st.query_params.get("lang", "")
if idioma not in TEXTOS:
    idioma = "pt" if (st.context.locale or "pt").lower().startswith("pt") else "en"
t = TEXTOS[idioma]

st.set_page_config(layout="wide")
st.html(Path(__file__).parent / "assistente" / "case.css")

with st.container(key="lp-topo", horizontal=True, vertical_alignment="center"):
    st.html(f'<div class="lp marca"><img src="{marca.LOGO}" alt="{marca.EMPRESA}"><b>{marca.NOME}</b></div>')
    st.page_link("case.py", label=t.outro, query_params={"lang": t.outro_nome})

with st.container(key="lp-escura-heroi"):
    esquerda, direita = st.columns([1.35, 1], gap="large", vertical_alignment="center")
    with esquerda:
        st.html(
            f'<div class="lp heroi"><p class="etiqueta">{t.tipo}</p>'
            f"<h1>{t.titulo} <span>{t.destaque}</span></h1><p>{t.chamada}</p></div>"
        )
        with st.container(key="lp-acoes", horizontal=True):
            with st.container(key="lp-botao-ver", width="content"):
                st.page_link(DEMO, label=t.ver)
            with st.container(key="lp-vazado-perguntar", width="content"):
                st.page_link(DEMO, label=t.perguntar, query_params={"nova": "1"})
        st.html(f'<div class="lp"><p class="apoio">{t.apoio}</p></div>')
    direita.html(prova(t, idioma))

with st.container(key="lp-branca-problema"):
    for coluna, partes in zip(st.columns(2, gap="large"), (t.problema, t.solucao), strict=True):
        coluna.html(f'<div class="lp">{bloco(*partes)}</div>')

with st.container(key="lp-clara-resultado"):
    numeros = "".join(f"<div><dt>{texto}</dt><dd>{valor}</dd></div>" for valor, texto in t.numeros)
    st.html(
        f'<div class="lp"><h2>{t.resultado}</h2><dl class="numeros">{numeros}</dl>'
        f'<div class="ressalva-do-case">{bloco(*t.limites, nivel=3)}'
        f"{externo(marca.arquivo('evals/README.md'), t.metodo)}</div></div>"
    )

with st.container(key="lp-branca-avaliar"):
    st.html(f'<div class="lp"><h2>{t.avaliar}</h2></div>')
    valor, engenharia = st.columns(2, gap="medium")
    with valor.container(key="lp-cartao-valor", height="stretch"):
        passos = "".join(f"<li>{p}</li>" for p in t.passos)
        st.html(f'<div class="lp">{bloco(*t.valor, nivel=3)}<ol>{passos}</ol></div>')
        st.page_link(DEMO, label=t.sem_resposta, query_params={"exemplo": "multa"})
        with st.container(key="lp-botao-abrir", width="content"):
            st.page_link(DEMO, label=t.abrir)
    with engenharia.container(key="lp-cartao-engenharia", height="stretch"):
        st.html(f'<div class="lp">{bloco(*t.engenharia, nivel=3)}</div>')
        st.page_link(DEMO, label=t.tecnico, query_params={"tecnico": "1"})
        links = "".join(externo(marca.arquivo(caminho), nome) for caminho, nome in t.arquivos)
        st.html(f'<div class="lp links">{links}{externo(marca.REPOSITORIO, t.repositorio, "contorno")}</div>')

with st.container(key="lp-clara-usar"):
    st.html(f'<div class="lp"><h2>{t.usar}</h2></div>')
    gratis, chave, maquina = st.columns(3, gap="large")
    limites = {"por_visitante": publico.POR_VISITANTE, "por_dia": publico.POR_DIA}
    with gratis:
        titulo, texto, acao = t.gratis
        st.html(f'<div class="lp">{bloco(titulo, texto.format(**limites), nivel=3)}</div>')
        st.page_link(DEMO, label=acao, query_params={"nova": "1"})
    with chave:
        titulo, texto, acao = t.chave
        st.html(f'<div class="lp">{bloco(titulo, texto, nivel=3)}</div>')
        st.page_link(DEMO, label=acao, query_params={"nova": "1", "chave": "1"})
    with maquina:
        titulo, texto, acao = t.maquina
        st.html(
            f'<div class="lp">{bloco(titulo, texto, nivel=3)}'
            f'<div class="links">{externo(marca.arquivo(t.guia), acao)}</div></div>'
        )

with st.container(key="lp-escura-rodape"):
    st.html(
        f'<div class="lp rodape-do-case"><div><p class="assinatura">{marca.ASSINATURA}</p>'
        f"<p>{t.papel}</p><p>{t.licenca}</p></div><div>{externo(marca.SITE, t.site)}"
        f"{externo(marca.LINKEDIN, 'LinkedIn')}{externo(marca.REPOSITORIO, 'GitHub')}</div></div>"
    )
