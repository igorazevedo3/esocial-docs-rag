"""A conversa com o manual, em /demo. Quem abre este arquivo é o pagina.py.

O Streamlit roda este arquivo de novo a cada clique. O que precisa durar fica em `st.session_state`.
"""

import logging
import os
import re
import threading
import time
import uuid
from dataclasses import dataclass, field
from html import escape
from typing import Any

import streamlit as st

from assistente import chave, exemplos, marca, publico, servico
from assistente.apresentacao import RESSALVA, medidas, passos, posicao_do_citado, quadros
from assistente.fontes import FONTES
from assistente.responder import CANCELADA, Cancelada

MAXIMO_DE_LETRAS = 1000
ETAPAS = {
    "escrever": "Escrevendo a resposta…",
    "conferir": "Conferindo as frases citadas…",
    "sustentar": "Conferindo as frases citadas…",
}
AVISO_DE_TESTE = (
    "Na prova final, o assistente acertou 38 de 48 respostas. Ele pode apresentar um caso particular "
    "como regra geral. Confira a página do manual antes de agir."
)
PROCURANDO = "Procurando no manual…"
COMO_RODAR = marca.arquivo("README.pt.md#rode-na-sua-máquina")
CRIAR_CHAVE = "https://platform.openai.com/api-keys"
SOBRE_A_CHAVE = (
    "Some ao recarregar a página e não é gravada. Custa cerca de US$ 0,001 por pergunta, na sua conta. "
    f"[Crie uma chave]({CRIAR_CHAVE}) só para o teste, com validade e limite de gasto, e revogue no fim."
)
SITUACOES = {
    "respondida": "O manual responde",
    "nao_encontrada": "Não encontrei no manual",
    "versao_nao_coberta": "Não tenho essa versão do manual",
}
O_QUE_FAZER = (
    "Tente outras palavras ou cite o evento, como S-2210. Se a dúvida for sobre lei ou multa, "
    "consulte a legislação ou quem cuida da parte jurídica."
)
ESTILO = """<style>
.stMainBlockContainer{max-width:924px;padding-top:0;padding-bottom:2rem}
/* A hospedagem põe uma barra (Fork, GitHub, menu) por cima do topo, e ela engole os cliques. */
.stAppHeader{display:none}
[data-testid="stBottomBlockContainer"]{max-width:924px!important;padding-top:12px!important;
padding-bottom:12px!important}
[data-testid="stChatInputSubmitButton"]:not(:disabled){background:#F48A3E;color:#14284C}
/* Sem o botão de mostrar a senha: o Tab parava nele, e o Streamlit não registrava a chave. */
.st-key-chave button{display:none}
.st-key-topo h1,.r h3{font-family:Montserrat,sans-serif}
.st-key-topo label>div:first-of-type{background:#5A6E94}
.st-key-topo label:has(input:checked)>div:first-of-type{background:#C2601A}
.st-key-topo{background:#0E1D38;box-shadow:0 0 0 100vmax #0E1D38;clip-path:inset(0 -100vmax);
padding:22px 0 18px}
.st-key-topo .nome{display:flex;gap:12px;align-items:center}
.st-key-topo h1{color:#fff;font-size:clamp(20px,3vw,24px);font-weight:800;line-height:1.2;padding:0;margin:0}
.st-key-topo h1 span{color:#F48A3E}
.st-key-topo p{color:#CBD5E6;margin:2px 0 0;font-size:15px}
.st-key-topo button{background:transparent;color:#fff;border-color:#5A6E94;min-height:44px}
.st-key-topo button:hover{color:#fff;border-color:#F48A3E}
.st-key-topo img{width:40px;height:40px;border-radius:6px}
.st-key-topo [data-testid="stPageLink-NavLink"]{min-height:44px}
.st-key-topo [data-testid="stPageLink-NavLink"] p{color:#fff;margin:0;text-decoration:underline}
.st-key-topo label p{color:#fff;font-weight:600;margin:0}
.st-key-topo label{min-height:44px;align-items:center}
.pergunta{display:flex;justify-content:flex-end;margin-top:12px}
.pergunta h2{margin:0;padding:12px 18px;max-width:85%;border-radius:16px 16px 4px 16px;background:#1E3A6B;
color:#fff;font-family:inherit;font-size:17px;font-weight:500;line-height:1.5;letter-spacing:0;overflow-wrap:anywhere}
[class*="st-key-cartao"]{background:#fff;border:1px solid #E2E5EB;border-radius:16px 16px 16px 4px;
padding:clamp(18px,3vw,28px)}
.r{display:flex;flex-direction:column;gap:16px;font-size:16px;line-height:1.55;overflow-wrap:anywhere}
.r p{margin:0}
.r h3{margin:4px 0 0;padding:0;font-size:17px;font-weight:700;color:#1E3A6B}
.r .topo{display:flex;flex-wrap:wrap;gap:6px 12px;align-items:center;font-size:15px;color:#4A5568}
.r .selo{padding:3px 12px;border-radius:999px;color:#fff;font-weight:700;background:#4A5568}
.r .selo.respondida{background:#23704A}
.r .afirmacao{font-size:17px;line-height:1.6}
.r .n{font-size:15px;font-weight:700;color:#255CA6}
.r .ressalva{padding:14px 18px;border:2px solid #F48A3E;border-radius:10px}
.r .dica{padding:14px 18px;background:#EFF1F5;border-radius:10px}
.r .ressalva b,.r .dica b{display:block}
.r .citacao{padding:14px 18px 6px;background:#F5E9D7;border-radius:10px}
.r .citacao .fonte{font-size:15px;color:#4A4034;margin-bottom:6px}
.r .citacao a{display:inline-flex;align-items:center;min-height:44px;font-size:15px;font-weight:600;
color:#1E3A6B}
.r ol{margin:0;padding-left:22px}
.r .nota{font-size:15px;color:#4A5568}
.r table{width:100%;border-collapse:collapse;font-size:15px}
.r th,.r td{padding:9px 6px;text-align:left;border:0;border-bottom:1px solid #E2E5EB}
.r th,.r td:not(:first-child){white-space:nowrap}
.r th{color:#4A5568;border-bottom:2px solid #1E3A6B}
.r tr.citado{background:#F5E9D7;font-weight:700}
.r tr.fora{color:#5B6578}
.inteiro{white-space:nowrap}
.rodape{font-size:14px;color:#4A5568;border-top:1px solid #E2E5EB;padding-top:14px;margin-top:12px}
[class*="st-key-sugestao"] button{justify-content:flex-start;text-align:left;color:#1E3A6B;min-height:44px}
button:focus-visible,a:focus-visible,[data-testid="stChatInput"]:focus-within{
outline:3px solid #F48A3E;outline-offset:2px}
@media (max-width:640px){.r table{font-size:13px}.r th,.r td{padding:8px 3px}}
</style>"""


@dataclass
class Trabalho:
    """Uma pergunta sendo respondida em segundo plano."""

    etapa: str = PROCURANDO
    execucao: dict[str, Any] | None = None
    falha: str = ""
    pede_chave: bool = False
    cancelado: threading.Event = field(default_factory=threading.Event)
    linha: threading.Thread | None = None


def trabalhar(
    trabalho: Trabalho, pergunta: str, versao: str | None, visitante: str, chave_propria: str | None
) -> None:
    def avisar(etapa: str) -> None:
        if trabalho.cancelado.is_set():
            raise Cancelada
        trabalho.etapa = ETAPAS.get(etapa, PROCURANDO)

    try:
        execucao = servico.responder(
            pergunta, versao=versao, avisar=avisar, visitante=visitante, chave=chave_propria
        )
        trabalho.execucao, trabalho.falha = execucao, execucao["erro"] or ""
    except servico.Indisponivel as erro:
        trabalho.falha = f"{erro} Os exemplos continuam abrindo."
        trabalho.pede_chave = isinstance(erro, servico.PedeChave)
    except Exception:
        logging.exception("A pergunta falhou")
        trabalho.falha = "Algo falhou aqui, e a pergunta não foi respondida. Tente de novo."


def texto(valor: str) -> str:
    """Tudo o que vem do modelo, do manual ou de quem pergunta passa por aqui antes de virar HTML."""
    return re.sub(r"\bS-\d[\d.]*", r'<span class="inteiro">\g<0></span>', escape(valor))


def html_da_resposta(execucao: dict[str, Any], gravada: bool) -> str:
    resposta = execucao["resposta"]
    situacao = resposta["situacao"]
    aviso = texto(resposta["aviso"]) + (" Exemplo gravado." if gravada else "")
    partes = [
        f'<div class="topo"><span class="selo {situacao}">{SITUACOES[situacao]}</span>'
        f"<span>{aviso}</span></div>"
    ]
    if situacao == "nao_encontrada" and resposta["afirmacoes"]:
        partes.append("<p><b>O mais próximo que o manual traz:</b></p>")
    for a in resposta["afirmacoes"]:
        numeros = " ".join(f"[{n}]" for n in a["citacoes"])
        partes.append(f'<p class="afirmacao">{texto(a["texto"])} <span class="n">{numeros}</span></p>')
        if a["ressalva"]:
            partes.append(f'<div class="ressalva"><b>{RESSALVA}</b>{texto(a["ressalva"])}</div>')
    if situacao == "nao_encontrada":
        partes.append(f'<div class="dica"><b>O que fazer agora</b>{texto(O_QUE_FAZER)}</div>')
    if resposta["citacoes"]:
        partes.append("<h3>Onde está no manual</h3>")
    for n, c in enumerate(resposta["citacoes"], 1):
        item = c["item"] if c["item"] == c["bloco"] else f"item {c['item']}"
        fonte = (
            f"<b>[{n}] {texto(c['secao'])} · {texto(item)} · página {c['pagina']}</b> · versão {c['versao']}"
        )
        partes.append(
            f'<div class="citacao"><div class="fonte">{fonte}</div><p>“{texto(c["frase"])}”</p>'
            f'<a href="{escape(c["link"])}" target="_blank" rel="noopener">'
            "Abrir o manual nesta página (PDF, nova aba)</a></div>"
        )
    return f'<div class="r">{"".join(partes)}</div>'


def mostrar_diagnostico(execucao: dict[str, Any]) -> None:
    lista = "".join(f"<li>{texto(p)}</li>" for p in passos(execucao))
    resumo = f"<p><b>Posição do trecho citado:</b> {texto(posicao_do_citado(execucao))}.</p>"
    st.html(f'<div class="r"><h3>Como a resposta foi achada</h3><ol>{lista}</ol>{resumo}</div>')
    todos = quadros(execucao)
    # Na busca só por sentido, as colunas da BM25 e da fusão não dizem nada.
    hibrida = any(x.bm25 != "–" for q in todos for x in q.linhas)
    nomes = ("Trecho", "Vetorial", "BM25", "Fusão", "Modelo") if hibrida else ("Trecho", "Vetorial", "Modelo")
    titulos = "".join(f"<th>{n}</th>" for n in nomes)
    if todos:
        for aba, quadro in zip(st.tabs([q.nome for q in todos]), todos, strict=True):
            linhas = ""
            for x in quadro.linhas:
                classe = {"citado": "citado", "não leu": "fora"}.get(x.modelo, "")
                etapas = (x.vetorial, x.bm25, x.fusao) if hibrida else (x.vetorial,)
                celulas = (texto(x.origem), *etapas, x.modelo)
                linhas += f'<tr class="{classe}">' + "".join(f"<td>{c}</td>" for c in celulas) + "</tr>"
            aba.html(
                f'<div class="r"><p class="nota">Consulta: {texto(quadro.consulta)}</p><table><thead><tr>'
                f"{titulos}</tr></thead>"
                f"<tbody>{linhas}</tbody></table></div>"
            )
    explica = (
        "A fusão (RRF) junta a busca vetorial, por sentido, e a BM25, por palavra. "
        if hibrida
        else "A busca vetorial compara sentidos, não palavras. "
    )
    st.html(
        '<div class="r"><p class="nota">Os números são a posição do trecho em cada etapa. '
        f"{explica}"
        "O fundo creme marca o trecho citado.</p>"
        f'<p class="nota">{medidas(execucao)}</p></div>'
    )


def nova_mensagem(pergunta: str, **campos: Any) -> None:
    st.session_state.mensagens.append({"pergunta": pergunta, **campos})
    st.session_state.rolar = len(st.session_state.mensagens) > 1


def abrir_exemplo(nome: str) -> None:
    nova_mensagem(exemplos.PERGUNTAS[nome], execucao=exemplos.carregar()[nome], exemplo=nome)


def cancelar(mensagem: dict[str, Any]) -> None:
    mensagem.pop("trabalho").cancelado.set()
    mensagem["nota"] = CANCELADA


def limpar() -> None:
    for mensagem in st.session_state.mensagens:
        if "trabalho" in mensagem:
            mensagem["trabalho"].cancelado.set()
    st.session_state.mensagens = []


def chave_digitada() -> str | None:
    return (st.session_state.get("chave") or "").strip() or None


def abrir_pelo_link() -> None:
    """Atende os links da apresentação e do README. O pedido sai do endereço para não se repetir."""
    pedido = st.query_params.to_dict()
    if not pedido:
        return
    st.query_params.clear()
    if "nova" in pedido:
        limpar()
    if pedido.get("exemplo") in exemplos.PERGUNTAS:
        limpar()
        abrir_exemplo(pedido["exemplo"])
    if "tecnico" in pedido:
        st.session_state.tecnico = True
    if "chave" in pedido:
        st.session_state.pedir_chave = True


def enviar() -> None:
    pergunta = (st.session_state.pergunta or "").strip()
    if not pergunta:
        return
    trabalho = Trabalho()
    versao = st.session_state.get("versao")
    sessao = st.session_state.setdefault("sessao", uuid.uuid4().hex)
    visitante = publico.identificar(st.context.ip_address, sessao)
    dados = (trabalho, pergunta, versao, visitante, chave_digitada())
    trabalho.linha = threading.Thread(target=trabalhar, args=dados, daemon=True)
    trabalho.linha.start()
    nova_mensagem(pergunta, trabalho=trabalho)


def esperar(mensagem: dict[str, Any], numero: int) -> None:
    """Mostra a etapa até a resposta chegar. Um clique interrompe esta espera, mas não o trabalho."""
    trabalho: Trabalho = mensagem["trabalho"]
    with st.container(key=f"cartao-espera-{numero}", horizontal=True, vertical_alignment="center"):
        etapa = st.empty()
        st.button("Cancelar", on_click=cancelar, args=(mensagem,), key=f"cancelar-{numero}")
    mostrada = ""
    assert trabalho.linha is not None
    while trabalho.linha.is_alive():
        if trabalho.etapa != mostrada:
            mostrada = trabalho.etapa
            etapa.html(f'<div class="r" role="status"><b>{mostrada}</b></div>')
        time.sleep(0.1)
        st.session_state.get("mensagens")  # dá ao Streamlit a chance de atender um clique
    del mensagem["trabalho"]
    if trabalho.falha:
        mensagem["nota"] = trabalho.falha
        st.session_state.pedir_chave = trabalho.pede_chave
    else:
        assert trabalho.execucao is not None
        mensagem["execucao"] = trabalho.execucao
        st.session_state.pedir_chave = False
        if "restam" in trabalho.execucao:
            st.session_state.restam = trabalho.execucao["restam"]
    st.session_state.rolar = True
    st.rerun()


def rolar_ate_a_ultima() -> None:
    """Leva a tela até a última pergunta, uma vez por mensagem nova e uma quando a resposta chega."""
    if st.session_state.pop("rolar", False):
        # O horário muda o texto do script. Sem isso, o navegador não o roda de novo.
        st.html(
            f"<script>/* {time.time()} */ setTimeout(() => [...document.querySelectorAll('.pergunta')].pop()"
            "?.scrollIntoView({block: 'start'}), 150)</script>",
            unsafe_allow_javascript=True,
        )


st.set_page_config(layout="centered")
st.html(ESTILO)
if "mensagens" not in st.session_state:
    st.session_state.mensagens = []
    abrir_exemplo("acidente")
abrir_pelo_link()
mensagens: list[dict[str, Any]] = st.session_state.mensagens
ocupada = any("trabalho" in m for m in mensagens)
minha_chave = chave_digitada()
com_a_minha = minha_chave is not None and chave.FORMATO.fullmatch(minha_chave) is not None
ao_vivo = com_a_minha or bool(os.environ.get("OPENAI_API_KEY"))
aberta_ao_publico = ao_vivo and publico.endereco() is not None
restam = st.session_state.get("restam")

with st.container(key="topo", horizontal=True, vertical_alignment="center"):
    st.html(
        f'<div class="nome"><img src="{marca.LOGO}" alt="{marca.EMPRESA}"><div>'
        "<h1>Pergunte ao <span>manual do eSocial</span></h1>"
        "<p>Toda resposta vem com a frase do manual e a página.</p></div></div>"
    )
    st.page_link("case.py", label="Sobre o case")
    st.button("Limpar conversa", on_click=limpar)
    tecnico = st.toggle("Modo técnico", key="tecnico")

# O campo vem antes das mensagens no código para continuar na tela enquanto a resposta não chega.
with st.bottom:
    if tecnico and ao_vivo:
        st.selectbox(
            "Versão do manual",
            list(FONTES),
            index=None,
            key="versao",
            placeholder="Versão automática",
            label_visibility="collapsed",
        )
    with st.expander(
        "Usando a sua chave da OpenAI" if com_a_minha else "Usar a minha chave da OpenAI",
        expanded=not com_a_minha and (restam == 0 or st.session_state.get("pedir_chave", False)),
    ):
        st.text_input(
            "Cole a chave da OpenAI e tecle Enter",
            key="chave",
            type="password",
            placeholder="sk-…",
            autocomplete="off",
        )
        if minha_chave and not com_a_minha:
            st.error(chave.FORA_DO_FORMATO)
        st.caption(SOBRE_A_CHAVE)
    st.chat_input(
        "Escreva sua pergunta" if ao_vivo else "Só exemplos, por enquanto",
        key="pergunta",
        on_submit=enviar,
        max_chars=MAXIMO_DE_LETRAS,
        disabled=ocupada or not ao_vivo or (minha_chave is not None or restam == 0) and not com_a_minha,
    )
    custo = " Usa a sua chave da OpenAI, cerca de US$ 0,001 por pergunta." if tecnico else ""
    if aberta_ao_publico:
        if com_a_minha:
            limite = "Usa a sua chave da OpenAI, cerca de US$ 0,001 por pergunta."
        elif restam is None:
            limite = f"Até {publico.POR_VISITANTE} perguntas em 24 horas."
        else:
            limite = f"Restam {restam} de {publico.POR_VISITANTE} perguntas em 24 horas."
        st.caption(f"{limite} Não escreva dados pessoais. O assistente não lembra das perguntas anteriores.")
    elif ao_vivo:
        st.caption(f"Escreva a pergunta completa: o assistente não usa as anteriores.{custo}")
    else:
        st.caption(
            "Para fazer a sua pergunta, use a sua chave da OpenAI. "
            f"Se você programa, [rode o projeto no seu computador]({COMO_RODAR})."
        )

if aberta_ao_publico:
    st.html(f'<div class="r"><div class="ressalva"><b>Versão de teste</b>{AVISO_DE_TESTE}</div></div>')
conversa, sugestoes = st.container(), st.container()
with sugestoes:
    faltam = [n for n in exemplos.PERGUNTAS if n not in [m.get("exemplo") for m in mensagens]]
    if faltam and not ocupada:
        st.caption("Veja também" if mensagens else "Comece por um exemplo")
        for nome in faltam:
            st.button(
                exemplos.PERGUNTAS[nome].replace("[", "\\["),
                key=f"sugestao-{nome}",
                on_click=abrir_exemplo,
                args=(nome,),
            )
    st.html(
        '<div class="rodape">Fonte: Manual de Orientação do eSocial (MOS) S-1.3, versões '
        f"{' e '.join(FONTES)}, licença CC BY-ND 3.0. Projeto independente, sem vínculo com o governo. "
        f"A resposta é gerada por IA e pode errar. {marca.ASSINATURA}.</div>"
    )
with conversa:
    for numero, mensagem in enumerate(mensagens):
        st.html(f'<div class="pergunta"><h2>{texto(mensagem["pergunta"])}</h2></div>')
        if numero == len(mensagens) - 1:
            rolar_ate_a_ultima()
        if "trabalho" in mensagem:
            esperar(mensagem, numero)
            continue
        with st.container(key=f"cartao-{numero}"):
            if "nota" in mensagem:
                st.html(f'<div class="r" role="status"><p>{texto(mensagem["nota"])}</p></div>')
            else:
                st.html(html_da_resposta(mensagem["execucao"], "exemplo" in mensagem))
                if tecnico:
                    mostrar_diagnostico(mensagem["execucao"])
