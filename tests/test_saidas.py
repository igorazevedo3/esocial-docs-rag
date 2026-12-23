"""Terminal, API e página mostram o mesmo registro. Nada aqui usa a internet, a chave ou o banco."""

import copy
import sys
import time
from collections.abc import Callable
from types import ModuleType
from typing import Any

import psycopg
import pytest
from fastapi.testclient import TestClient
from streamlit.testing.v1 import AppTest

import assistente
from assistente import exemplos, publico, servico
from assistente.__main__ import mostrar_execucao
from assistente.api import app
from assistente.apresentacao import passos, posicao_do_citado, quadros

api = TestClient(app)
NOMES = list(exemplos.PERGUNTAS)


def pagina() -> AppTest:
    return AppTest.from_file("../pagina.py", default_timeout=20).switch_page("demo.py").run()


def tela(aberta: AppTest) -> str:
    assert not aberta.exception
    return " ".join(h.proto.body for h in aberta.get("html")).replace('<span class="inteiro">', "")


def legendas(aberta: AppTest) -> str:
    return " ".join(c.value for c in aberta.caption)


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
    def desligado(endereco: str | None = None) -> None:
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
    def responder(
        pergunta: str, versao: str | None, avisar: Callable[[str], None], visitante: str, chave: str | None
    ) -> dict[str, Any]:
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


# --- página pública

REMOTO = "postgresql://esocial_app:segredo@127.0.0.1:1/postgres"


@pytest.fixture
def no_ar(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("OPENAI_API_KEY", "falsa")
    monkeypatch.setenv("DATABASE_URL_PUBLICO", REMOTO)


def test_pagina_publica_avisa_que_e_teste_e_conta_as_perguntas(
    no_ar: None, monkeypatch: pytest.MonkeyPatch
) -> None:
    respostas = iter([4, 0])
    monkeypatch.setattr(
        servico,
        "responder",
        falso(lambda: exemplos.carregar()["acidente"] | {"restam": next(respostas)}),
    )
    aberta = pagina()
    assert "Versão de teste" in tela(aberta) and "38 de 48" in tela(aberta)
    assert "Até 5 perguntas" in legendas(aberta) and "dados pessoais" in legendas(aberta)
    aberta.chat_input[0].set_value("Qual é o prazo?").run()
    assert "Restam 4 de 5" in legendas(terminar(aberta))
    aberta.chat_input[0].set_value("E o outro?").run()
    assert "Restam 0 de 5" in legendas(terminar(aberta))
    assert aberta.chat_input[0].disabled


def test_sem_banco_publico_nao_ha_aviso_de_teste(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("OPENAI_API_KEY", "falsa")
    monkeypatch.delenv("DATABASE_URL_PUBLICO", raising=False)
    assert "Versão de teste" not in tela(pagina())


def test_pagina_publica_com_banco_fora_do_ar_mantem_os_exemplos_e_nao_mostra_o_endereco(no_ar: None) -> None:
    aberta = pagina()
    aberta.chat_input[0].set_value("Qual é o prazo?").run()
    visto = tela(terminar(aberta))
    assert "fora do ar agora" in visto and "Os exemplos continuam abrindo." in visto
    assert "esocial_app" not in visto and "127.0.0.1" not in visto
    aberta.button(key="sugestao-multa").click().run()
    assert "Não encontrei no manual" in tela(aberta)


def test_visitante_vira_um_codigo_que_nao_mostra_o_ip(no_ar: None) -> None:
    um = publico.identificar("8.8.8.8", "a")
    assert um == publico.identificar("8.8.8.8", "b") != publico.identificar("8.8.4.4", "a")
    assert "8.8.8.8" not in um
    # Sem IP, ou com o IP interno da hospedagem, conta por sessão. Senão, todos dividiriam as 5 perguntas.
    for interno in (None, "10.0.0.1", "nada"):
        assert publico.identificar(interno, "a") != publico.identificar(interno, "b")
    assert publico.identificar("2001:4860::1", "a") == publico.identificar("2001:4860::2", "a")


# --- a chave de quem visita

DO_VISITANTE = "sk-proj-visitante-0123456789"


def test_pagina_usa_a_chave_digitada_e_nao_mexe_na_cota(no_ar: None, monkeypatch: pytest.MonkeyPatch) -> None:
    recebidas: list[str | None] = []

    def responder(pergunta: str, chave: str | None, **resto: Any) -> dict[str, Any]:
        recebidas.append(chave)
        return exemplos.carregar()["acidente"] | ({} if chave else {"restam": 0})

    monkeypatch.setattr(servico, "responder", responder)
    aberta = pagina()
    aberta.chat_input[0].set_value("Grátis?").run()
    terminar(aberta)
    assert aberta.chat_input[0].disabled and aberta.expander[0].proto.expanded
    aberta.text_input(key="chave").set_value(f" {DO_VISITANTE} ").run()
    assert not aberta.chat_input[0].disabled and "Usa a sua chave" in legendas(aberta)
    aberta.chat_input[0].set_value("Com a minha?").run()
    terminar(aberta)
    aberta.text_input(key="chave").set_value("").run()
    assert recebidas == [None, DO_VISITANTE]
    assert "Restam 0 de 5" in legendas(aberta) and aberta.chat_input[0].disabled


def test_chave_errada_trava_o_envio_em_vez_de_usar_a_da_pagina(no_ar: None) -> None:
    aberta = pagina()
    aberta.text_input(key="chave").set_value("minha senha").run()
    assert aberta.chat_input[0].disabled
    assert "não parece ser da OpenAI" in aberta.error[0].value


def test_falha_que_outra_chave_resolve_abre_o_campo(no_ar: None, monkeypatch: pytest.MonkeyPatch) -> None:
    def recusada() -> dict[str, Any]:
        raise servico.PedeChave("As perguntas de hoje acabaram para todos os visitantes.")

    monkeypatch.setattr(servico, "responder", falso(recusada))
    aberta = pagina()
    assert not aberta.expander[0].proto.expanded
    aberta.chat_input[0].set_value("Qual é o prazo?").run()
    assert "acabaram para todos" in tela(terminar(aberta))
    assert aberta.expander[0].proto.expanded


def test_chave_do_visitante_libera_a_pergunta_quando_a_pagina_nao_tem_chave(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    aberta = pagina()
    assert aberta.chat_input[0].disabled
    aberta.text_input(key="chave").set_value(DO_VISITANTE).run()
    assert not aberta.chat_input[0].disabled


@pytest.mark.parametrize("sem_carimbo", [True, False])
def test_arquivos_trocados_com_a_pagina_no_ar(monkeypatch: pytest.MonkeyPatch, sem_carimbo: bool) -> None:
    """O Streamlit Cloud troca os arquivos sem reiniciar o Python, e o servico.py antigo fica na memória."""
    monkeypatch.setenv("OPENAI_API_KEY", "falsa")
    monkeypatch.delenv("DATABASE_URL_PUBLICO", raising=False)
    monkeypatch.setenv("DATABASE_URL", "postgresql://ninguem@127.0.0.1:1/nada")
    for nome in [n for n in sys.modules if n.split(".")[0] == "assistente"]:
        monkeypatch.setitem(sys.modules, nome, sys.modules[nome])  # Volta ao normal no fim do teste.
    antigo: Any = ModuleType("assistente.servico")
    antigo.responder = lambda pergunta, versao, avisar, visitante: {}
    monkeypatch.setitem(sys.modules, "assistente.servico", antigo)
    monkeypatch.setattr(assistente, "servico", antigo)
    if sem_carimbo:
        monkeypatch.delattr(assistente, "em_dia", raising=False)
    else:
        monkeypatch.setattr(assistente, "_AO_CARREGAR", {}, raising=False)
    aberta = pagina()
    aberta.chat_input[0].set_value("E a jornada?").run()
    assert "Não consegui falar com o banco" in tela(terminar(aberta))
