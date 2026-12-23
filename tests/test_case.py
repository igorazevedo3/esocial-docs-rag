"""A apresentação do case: números que saem dos evals, links que existem e a demo a um clique."""

import json
import re
from dataclasses import asdict
from pathlib import Path
from statistics import mean, median

import pytest
from streamlit.testing.v1 import AppTest

from assistente import exemplos, marca, publico
from assistente.textos_case import TEXTOS

RAIZ = Path(__file__).parent.parent
PROVA = RAIZ / "evals" / "resultados" / "onda-7"


def abrir(rota: str = "../pagina.py", **pedido: str) -> AppTest:
    aberta = AppTest.from_file("../pagina.py", default_timeout=20)
    for nome, valor in pedido.items():
        aberta.query_params[nome] = valor
    if rota != "../pagina.py":
        aberta.switch_page(rota)
    aberta.run()
    assert not aberta.exception
    return aberta


def tela(aberta: AppTest) -> str:
    return " ".join(h.proto.body for h in aberta.get("html"))


def ancora(titulo: str) -> str:
    """Como o GitHub transforma um título em endereço."""
    return re.sub(r"[^\w\- ]", "", titulo.lower()).strip().replace(" ", "-")


@pytest.mark.parametrize("idioma", list(TEXTOS))
def test_endereco_principal_abre_na_apresentacao(idioma: str) -> None:
    visto = tela(abrir(lang=idioma))
    t = TEXTOS[idioma]
    for esperado in (t.destaque, t.resultado, t.avaliar, t.usar, marca.ASSINATURA, marca.SITE):
        assert esperado in visto
    citacao = exemplos.carregar()["acidente"]["resposta"]["citacoes"][0]
    assert citacao["frase"] in visto and f"p. {citacao['pagina']}" in visto
    assert f"{publico.POR_VISITANTE} " in visto and f"{publico.POR_DIA} " in visto


@pytest.mark.parametrize("idioma", list(TEXTOS))
def test_numeros_da_apresentacao_sao_os_da_prova_final(idioma: str) -> None:
    notas = [json.loads(a.read_text("utf-8"))["linhas"][0] for a in PROVA.glob("juiz-*-rodada-*.json")]
    rodadas = [json.loads(a.read_text("utf-8"))["linhas"][0] for a in PROVA.glob("resposta-*-rodada-*.json")]
    assert len(notas) == len(rodadas) == 3
    certas, total = sum(n["certas"] for n in notas), sum(n["perguntas"] for n in notas)
    recusas = sum(r["recusas_indevidas"] for r in rodadas)
    com_resposta = sum(r["perguntas_com_resposta"] for r in rodadas)
    execucoes = [p["execucao"] for r in rodadas for p in r["perguntas"]]
    custo = f"{mean(e['custo_usd'] for e in execucoes):.4f}"
    segundos = round(median(e["segundos"] for e in execucoes))
    t = TEXTOS[idioma]
    de = "de" if idioma == "pt" else "of"
    valores = [valor.replace("US$ ", "US$").replace(",", ".") for valor, _ in t.numeros]
    assert valores == [f"{certas}/{total}", f"{recusas} {de} {com_resposta}", "2", f"US${custo}"]
    assert f"{certas} {de} {total}" in t.resultado
    assert f"{segundos}\u00a0s" in t.numeros[3][1]
    # As 2 citações graves foram confirmadas à mão. A fonte é o README.
    leia = (RAIZ / ("README.pt.md" if idioma == "pt" else "README.md")).read_text("utf-8")
    assert re.search(r"\| (Citações graves|Serious citation errors)[^|]*\| 0 \| 2 \|", leia)


@pytest.mark.parametrize("idioma", list(TEXTOS))
def test_links_da_apresentacao_levam_a_algo_que_existe(idioma: str) -> None:
    t = TEXTOS[idioma]
    for caminho in [t.guia, *(c for c, _ in t.arquivos)]:
        arquivo, _, secao = caminho.partition("#")
        conteudo = (RAIZ / arquivo).read_text("utf-8")
        if secao:
            assert secao in [ancora(x) for x in re.findall(r"^#+ (.+)$", conteudo, re.MULTILINE)]


def test_todos_os_textos_existem_nos_dois_idiomas() -> None:
    pt, en = asdict(TEXTOS["pt"]), asdict(TEXTOS["en"])
    assert not [campo for campo in pt if campo != "traducao" and not (pt[campo] and en[campo])]
    assert all(len(pt[c]) == len(en[c]) for c in pt if isinstance(pt[c], tuple))


def test_links_da_apresentacao_abrem_a_demo_no_ponto_certo() -> None:
    aberta = abrir("demo.py", exemplo="multa", tecnico="1")
    assert [m["exemplo"] for m in aberta.session_state.mensagens] == ["multa"]
    assert aberta.toggle(key="tecnico").value is True
    aberta = abrir("demo.py", nova="1", chave="1")
    assert aberta.session_state.mensagens == [] and aberta.expander[0].proto.expanded
    assert not abrir("demo.py").expander[0].proto.expanded
