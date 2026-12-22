"""Terminal, API e página mostram o mesmo registro. Nada aqui usa a internet, a chave ou o banco."""

import copy
import time
from collections.abc import Callable
from typing import Any

import psycopg
import pytest
from fastapi.testclient import TestClient
from streamlit.testing.v1 import AppTest

from assistente import exemplos, servico
from assistente.__main__ import mostrar_execucao
from assistente.api import app
from assistente.apresentacao import passos, posicao_do_citado, quadros

api = TestClient(app)
NOMES = list(exemplos.PERGUNTAS)


def pagina() -> AppTest:
    return AppTest.from_file("../pagina.py", default_timeout=20).run()


def tela(aberta: AppTest) -> str:
    assert not aberta.exception
    return " ".join(h.proto.body for h in aberta.get("html")).replace('<span class="inteiro">', "")


def limpo(texto: str) -> str:
    return texto.replace("</span>", "")


def terminar(aberta: AppTest) -> AppTest:
    for _ in range(50):
        if not any("trabalho" in m for m in aberta.session_state.mensagens):
            return aberta
        time.sleep(0.05)
        aberta.run()
    raise AssertionError("a pergunta não terminou")


# --- a mesma resposta nas três saídas


@pytest.mark.parametrize("nome", NOMES)
def test_as_tres_saidas_mostram_a_mesma_resposta(nome: str, capsys: pytest.CaptureFixture[str]) -> None:
    gravada = exemplos.carregar()[nome]
    assert gravada["pergunta"] == exemplos.PERGUNTAS[nome]
    assert api.get(f"/exemplos/{nome}").json() == gravada

    mostrar_execucao(gravada, diagnostico=False)
    terminal = capsys.readouterr().out
    aberta = pagina()
    if nome != "acidente":
        aberta.button(key=f"sugestao-{nome}").click().run()
    na_pagina = limpo(tela(aberta))
    resposta = gravada["resposta"]
    esperados = [a["texto"] for a in resposta["afirmacoes"]] + [c["frase"] for c in resposta["citacoes"]]
    for esperado in [*esperados, resposta["aviso"]]:
        assert esperado in terminal and esperado in na_pagina


def test_exemplo_nao_guarda_texto_do_manual_alem_das_frases_citadas() -> None:
    for gravada in exemplos.carregar().values():
        for busca in gravada["buscas"]:
            for trecho in busca["trechos"]:
                assert set(trecho) == {"id", "origens", "vetorial", "bm25", "fusao", "final"}


# --- diagnóstico


def test_diagnostico_traz_a_posicao_em_cada_etapa() -> None:
    execucao = exemplos.carregar()["acidente"]
    primeira = quadros(execucao)[0]
    [citada] = [x for x in primeira.linhas if x.modelo == "citado"]
    gravado = next(t for t in execucao["buscas"][0]["trechos"] if citada.origem in t["origens"])
    # A busca atual é só por sentido. Sem posição na BM25, aparece um traço.
    esperado = tuple(f"{gravado[e]}º" if gravado[e] else "–" for e in ("vetorial", "bm25", "fusao"))
    assert (citada.vetorial, citada.bm25, citada.fusao) == esperado
    assert f"1ª busca, {citada.fusao}" in posicao_do_citado(execucao)
    assert passos(execucao)[0] == "Buscou na versão 13.2026."


def test_diagnostico_so_aparece_no_modo_tecnico() -> None:
    aberta = pagina()
    assert "Vetorial" not in tela(aberta)
    aberta.toggle(key="tecnico").set_value(True).run()
    assert "Vetorial" in tela(aberta) and "Posição do trecho citado" in tela(aberta)
    assert "BM25" not in tela(aberta)


def test_diagnostico_mostra_bm25_e_fusao_quando_a_busca_e_hibrida(monkeypatch: pytest.MonkeyPatch) -> None:
    gravada = copy.deepcopy(exemplos.carregar()["acidente"])
    gravada["buscas"][0]["trechos"][0]["bm25"] = 3
    monkeypatch.setattr(exemplos, "carregar", lambda: {"acidente": gravada})
    aberta = pagina()
    aberta.toggle(key="tecnico").set_value(True).run()
    assert "BM25" in tela(aberta) and "Fusão" in tela(aberta)


# --- API


def test_api_recusa_pergunta_vazia_longa_e_versao_desconhecida() -> None:
    for corpo in ({"pergunta": "  "}, {"pergunta": "a" * 1001}, {"pergunta": "x", "versao": "01.2020"}):
        assert api.post("/perguntar", json=corpo).status_code == 422
    assert api.get("/exemplos/nada").status_code == 404
    assert api.get("/exemplos").json() == exemplos.PERGUNTAS


def test_api_explica_o_que_falta(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    resposta = api.post("/perguntar", json={"pergunta": "Qual é o prazo?"})
    assert resposta.status_code == 503 and "Falta a OPENAI_API_KEY" in resposta.json()["detail"]


def test_banco_desligado_vira_mensagem_clara(monkeypatch: pytest.MonkeyPatch) -> None:
    def desligado() -> None:
        raise psycopg.OperationalError("connection refused")

    monkeypatch.setenv("OPENAI_API_KEY", "falsa")
    monkeypatch.setattr(servico.banco, "conectar", desligado)
    with pytest.raises(servico.Indisponivel, match="Não consegui falar com o banco"):
        servico.responder("Qual é o prazo?")


def test_api_nao_devolve_resposta_quando_o_modelo_falha(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(servico, "responder", lambda *a, **k: {"erro": "O modelo não respondeu."})
    assert api.post("/perguntar", json={"pergunta": "Qual é o prazo?"}).status_code == 502


# --- página


def falso(resultado: Callable[[], dict[str, Any]]) -> Callable[..., dict[str, Any]]:
    def responder(pergunta: str, versao: str | None, avisar: Callable[[str], None]) -> dict[str, Any]:
        avisar("buscar")
        return resultado()

    return responder


def test_pagina_responde_e_escapa_o_que_recebe(monkeypatch: pytest.MonkeyPatch) -> None:
    execucao = {**exemplos.carregar()["acidente"]}
    afirmacao = {**execucao["resposta"]["afirmacoes"][0], "ressalva": "falta <b>isto</b>"}
    execucao["resposta"] = {**execucao["resposta"], "afirmacoes": [afirmacao]}
    monkeypatch.setenv("OPENAI_API_KEY", "falsa")
    monkeypatch.setattr(servico, "responder", falso(lambda: execucao))
    aberta = pagina()
    assert not aberta.chat_input[0].disabled
    aberta.chat_input[0].set_value("<script>oi</script>").run()
    visto = tela(terminar(aberta))
    assert "&lt;script&gt;oi" in visto and "<script>oi" not in visto
    assert "pode faltar uma condição" in visto and "falta &lt;b&gt;isto" in visto


def test_pagina_sem_chave_desliga_a_pergunta_e_mantem_os_exemplos(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    aberta = pagina()
    assert aberta.chat_input[0].disabled
    assert "rode o projeto no seu computador" in " ".join(c.value for c in aberta.caption)
    aberta.button(key="sugestao-multa").click().run()
    assert "Não encontrei no manual" in tela(aberta)


def test_pagina_mostra_o_que_falta_e_mantem_os_exemplos(monkeypatch: pytest.MonkeyPatch) -> None:
    def fora_do_ar() -> dict[str, Any]:
        raise servico.Indisponivel("Não consegui falar com o banco.")

    monkeypatch.setenv("OPENAI_API_KEY", "falsa")
    monkeypatch.setattr(servico, "responder", falso(fora_do_ar))
    aberta = pagina()
    aberta.chat_input[0].set_value("Qual é o prazo?").run()
    assert "Não consegui falar com o banco. Os exemplos continuam abrindo." in tela(terminar(aberta))
    aberta.button(key="sugestao-multa").click().run()
    assert "Não encontrei no manual" in tela(aberta)


def test_limpar_conversa_volta_para_os_exemplos() -> None:
    aberta = pagina()
    next(b for b in aberta.button if b.label == "Limpar conversa").click().run()
    assert aberta.session_state.mensagens == []
    assert len([b for b in aberta.button if (b.key or "").startswith("sugestao-")]) == len(NOMES)
