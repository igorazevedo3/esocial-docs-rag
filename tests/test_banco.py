"""Indexação e busca em um Postgres de verdade, com vetores falsos que não usam a internet.

Pula quando não há banco na máquina. No CI, o banco é obrigatório.
"""

import contextlib
import json
import os
import threading
import traceback
from collections.abc import Iterator
from concurrent.futures import ThreadPoolExecutor
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from types import SimpleNamespace
from typing import Any

import psycopg
import pytest

from assistente import banco, embeddings, llm, publico, rastro, servico
from assistente.busca import Buscador, IndiceIncompleto
from assistente.chave import DoVisitante
from assistente.embeddings import MODELO
from assistente.indexar import indexar_itens
from assistente.itens import Linha, montar_itens
from assistente.responder import Decisao

TEMAS = ("jornada", "férias", "acidente", "multa")
chamadas: list[int] = []


def gerar_falso(textos: list[str], modelo: str) -> list[list[float]]:
    """Cada posição do vetor conta um tema. Assim, dá para saber de antemão quem é parecido com quem."""
    chamadas.append(len(textos))
    return [[0.1 + t.lower().count(tema) for tema in TEMAS] for t in textos]


def manual(versao: str, *regras: str) -> list:  # type: ignore[type-arg]
    linhas = [Linha(5, "S-2206 – Alteração", 17), Linha(5, "Informações adicionais:", 23)]
    linhas += [Linha(5 + i, f"{i}. {regra}", 2) for i, regra in enumerate(regras, 1)]
    return montar_itens(linhas, versao)


@pytest.fixture
def conexao() -> Iterator[banco.Conexao]:
    """Usa um schema só do teste, para não tocar no índice de verdade."""
    endereco = os.environ.get("DATABASE_URL", banco.ENDERECO)
    try:
        banco.conectar(endereco).close()
    except psycopg.OperationalError:
        if os.environ.get("CI"):
            raise
        pytest.skip("Banco desligado. Rode: docker compose up -d banco")
    with psycopg.connect(endereco, autocommit=True) as admin:
        admin.execute("DROP SCHEMA IF EXISTS teste CASCADE")
        admin.execute("CREATE SCHEMA teste")
        chamadas.clear()
        with banco.conectar(f"{endereco}?options=-csearch_path%3Dteste%2Cpublic") as aberta:
            yield aberta
        admin.execute("DROP SCHEMA teste CASCADE")


def contar(conexao: banco.Conexao) -> tuple[int, int]:
    linha = conexao.execute(
        "SELECT (SELECT count(*) FROM trechos), (SELECT count(*) FROM vetores)"
    ).fetchone()
    assert linha is not None
    return linha[0], linha[1]


def test_indexar_duas_vezes_nao_duplica_nem_paga_de_novo(conexao: banco.Conexao) -> None:
    itens = manual("a", "A jornada muda.", "As férias mudam.")
    indexar_itens(conexao, itens, gerar_falso)
    antes, pagas = contar(conexao), len(chamadas)
    indexar_itens(conexao, itens, gerar_falso)
    assert contar(conexao) == antes
    assert antes[0] == antes[1] > 0
    assert len(chamadas) == pagas


def test_reindexar_tira_o_trecho_que_mudou(conexao: banco.Conexao) -> None:
    indexar_itens(conexao, manual("a", "A jornada muda.", "As férias mudam."), gerar_falso)
    indexar_itens(conexao, manual("a", "A jornada muda.", "A multa muda."), gerar_falso)
    textos = [t.texto for t in banco.ler_trechos(conexao, "a", "item").values()]
    assert sorted(textos) == ["1. A jornada muda.", "2. A multa muda."]
    trechos, vetores = contar(conexao)
    assert trechos == vetores


@pytest.mark.parametrize("modo", ["vetorial", "bm25", "hibrida"])
@pytest.mark.parametrize("chunking", ["item", "tamanho"])
def test_busca_nunca_traz_outra_versao(conexao: banco.Conexao, modo: str, chunking: str) -> None:
    for versao in ("a", "b"):
        indexar_itens(conexao, manual(versao, "A jornada muda.", "As férias mudam.", "A multa."), gerar_falso)
    achados = Buscador(conexao, "a", chunking, gerar_falso).buscar("jornada", modo)
    assert achados and {r.trecho.versao for r in achados} == {"a"}


def test_resultado_traz_a_posicao_em_cada_etapa(conexao: banco.Conexao) -> None:
    indexar_itens(conexao, manual("a", "Férias e multa.", "Jornada, jornada.", "Um acidente."), gerar_falso)
    primeiro, *outros = Buscador(conexao, "a", "item", gerar_falso).buscar("jornada")
    assert primeiro.trecho.texto == "2. Jornada, jornada."
    assert (primeiro.posicao, primeiro.vetorial, primeiro.bm25) == (1, 1, 1)
    assert [r.bm25 for r in outros] == [None, None]
    assert [r.vetorial for r in outros] == [2, 3]


def test_indice_incompleto_avisa_em_vez_de_buscar_pela_metade(conexao: banco.Conexao) -> None:
    with pytest.raises(IndiceIncompleto, match="não está no banco"):
        Buscador(conexao, "a", "item", gerar_falso)
    indexar_itens(conexao, manual("a", "A jornada.", "As férias."), gerar_falso)
    conexao.execute("DELETE FROM vetores WHERE trecho_id = (SELECT min(trecho_id) FROM vetores)")
    incompletos = [c for c in ("item", "tamanho") if banco.sem_vetor(conexao, "a", c, MODELO)]
    with pytest.raises(IndiceIncompleto, match="1 trechos"):
        Buscador(conexao, "a", incompletos[0], gerar_falso).buscar("jornada")


class ReordenadorFalso:
    """Dá nota maior a quem fala de multa. Serve para saber de antemão a nova ordem."""

    nome = "falso"
    preparados: list[str] = []

    def preparar(self, trechos: list) -> None:  # type: ignore[type-arg]
        self.preparados += [t.texto for t in trechos]

    def pontuar(self, pergunta: str, trechos: list) -> list[float]:  # type: ignore[type-arg]
        return [t.texto.count("multa") for t in trechos]


def test_reranker_reordena_e_guarda_a_posicao_da_fusao(conexao: banco.Conexao) -> None:
    indexar_itens(conexao, manual("a", "Jornada, jornada.", "Jornada e multa.", "Um acidente."), gerar_falso)
    buscador = Buscador(conexao, "a", "item", gerar_falso)
    sem = buscador.buscar("jornada")
    com = buscador.buscar("jornada", reordenador=ReordenadorFalso())
    assert [r.trecho.texto for r in sem][:2] == ["1. Jornada, jornada.", "2. Jornada e multa."]
    assert com[0].trecho.texto == "2. Jornada e multa."
    assert (com[0].posicao, com[0].fusao) == (1, 2)
    assert {"embedding", "busca", "preparo", "reranker"} <= set(buscador.tempos)


# --- página pública


def endereco_do_teste() -> str:
    return f"{os.environ.get('DATABASE_URL', banco.ENDERECO)}?options=-csearch_path%3Dteste%2Cpublic"


@pytest.fixture
def aberto_ao_publico(conexao: banco.Conexao, monkeypatch: pytest.MonkeyPatch) -> banco.Conexao:
    conexao.execute(publico.TABELAS)
    conexao.commit()
    monkeypatch.setenv("OPENAI_API_KEY", "falsa")
    monkeypatch.setenv("DATABASE_URL_PUBLICO", endereco_do_teste())
    monkeypatch.setattr(rastro, "gravar", lambda *a: pytest.fail("gravou a pergunta do visitante"))
    return conexao


def test_visitante_tem_cinco_perguntas_e_a_falha_nao_desconta(aberto_ao_publico: banco.Conexao) -> None:
    primeira, restam = publico.reservar(aberto_ao_publico, "ana")
    assert restam == 4
    publico.devolver(aberto_ao_publico, primeira)
    assert [publico.reservar(aberto_ao_publico, "ana")[1] for _ in range(5)] == [4, 3, 2, 1, 0]
    with pytest.raises(publico.LimiteAtingido, match="Você já fez as 5"):
        publico.reservar(aberto_ao_publico, "ana")
    assert publico.reservar(aberto_ao_publico, "bia")[1] == 4
    aberto_ao_publico.execute("UPDATE uso SET criada_em = now() - interval '25 hours'")
    assert publico.reservar(aberto_ao_publico, "ana")[1] == 4
    assert aberto_ao_publico.execute("SELECT count(*) FROM uso").fetchone() == (1,)


def test_teto_do_dia_vale_com_perguntas_simultaneas_e_conta_as_falhas(
    aberto_ao_publico: banco.Conexao, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(publico, "POR_DIA", 6)
    publico.devolver(aberto_ao_publico, publico.reservar(aberto_ao_publico, "falhou")[0])

    def tentar(n: int) -> bool:
        with banco.conectar(endereco_do_teste()) as outra:
            try:
                publico.reservar(outra, f"visitante {n}")
            except publico.LimiteAtingido:
                return False
            return True

    with ThreadPoolExecutor(8) as juntas:
        assert sum(juntas.map(tentar, range(12))) == 5


def test_a_reserva_vale_antes_de_a_resposta_terminar(aberto_ao_publico: banco.Conexao) -> None:
    """Senão, quem perguntasse durante uma resposta passaria do limite ou ficaria esperando por ela."""
    with banco.conectar(endereco_do_teste()) as respondendo:
        publico.reservar(respondendo, "ana")
        aberto_ao_publico.execute("SET lock_timeout = '2s'")
        assert publico.reservar(aberto_ao_publico, "ana")[1] == 3


@pytest.mark.parametrize(
    ("erro", "descontada"), [(None, True), (servico.CANCELADA, True), ("O modelo não respondeu.", False)]
)
def test_servico_publico_conta_a_pergunta(
    aberto_ao_publico: banco.Conexao, monkeypatch: pytest.MonkeyPatch, erro: str | None, descontada: bool
) -> None:
    execucao = SimpleNamespace(erro=erro, para_gravar=lambda: {"erro": erro})
    falso: Any = lambda *a: SimpleNamespace(perguntar=lambda *b: execucao)  # noqa: E731
    monkeypatch.setattr(servico, "Assistente", falso)
    if descontada:
        assert servico.responder("Qual é o prazo?", visitante="ana") == {"erro": erro, "restam": 4}
    else:
        with pytest.raises(servico.Indisponivel, match="não contou no seu limite"):
            servico.responder("Qual é o prazo?", visitante="ana")
    assert publico.reservar(aberto_ao_publico, "ana")[1] == (3 if descontada else 4)


def test_publicar_copia_o_indice_e_o_manual_sem_gerar_vetores(conexao: banco.Conexao) -> None:
    linhas = [Linha(5, "S-2206 – Alteração", 17), Linha(5, "Conceito: a jornada muda.", 9)]
    with pytest.raises(IndiceIncompleto, match="incompleto"):
        publico.publicar(conexao, conexao, {"a": linhas})
    indexar_itens(conexao, montar_itens(linhas, "a"), gerar_falso)
    conexao.commit()
    pagas = len(chamadas)
    with psycopg.connect(endereco_do_teste(), autocommit=True) as admin:
        admin.execute("DROP SCHEMA IF EXISTS teste_publico CASCADE")
        admin.execute("CREATE SCHEMA teste_publico")
        try:
            remoto = endereco_do_teste().replace("teste%2C", "teste_publico%2C")
            with banco.conectar(remoto) as destino:
                for _ in range(2):
                    publico.publicar(conexao, destino, {"a": linhas})
                assert banco.ler_trechos(destino, "a", "item") == banco.ler_trechos(conexao, "a", "item")
                assert not banco.sem_vetor(destino, "a", "item", MODELO)
                assert publico.ler_itens(destino, "a") == montar_itens(linhas, "a")
                achados = Buscador(destino, "a", "item", gerar_falso).buscar("jornada", "vetorial")
                assert achados[0].vetorial == 1
        finally:
            admin.execute("DROP SCHEMA teste_publico CASCADE")
    assert len(chamadas) == pagas + 1  # só a pergunta da busca


# --- a chave de quem visita

DO_VISITANTE = "sk-proj-visitante-0123456789"
DA_PAGINA = "sk-proj-pagina-0123456789"


class Rede(BaseHTTPRequestHandler):
    """Faz o papel da OpenAI e do Langfuse. Guarda quem recebeu o quê."""

    recebidos: list[tuple[str, str, str]] = []
    recusar_em = ""

    def do_POST(self) -> None:
        corpo = self.rfile.read(int(self.headers["Content-Length"])).decode(errors="replace")
        autorizacao = self.headers.get("Authorization", "")
        self.recebidos.append((self.path, autorizacao, corpo))
        if self.recusar_em and self.recusar_em in self.path:
            chave = autorizacao.removeprefix("Bearer ")
            erro = {"message": f"Incorrect API key provided: {chave}", "code": "invalid_api_key"}
            return self.responder(401, {"error": erro})
        pedido = json.loads(corpo) if self.path.startswith("/v1") else {}
        if self.path == "/v1/embeddings":
            vetores = gerar_falso(pedido["input"], "")
            dados = [{"object": "embedding", "index": i, "embedding": v} for i, v in enumerate(vetores)]
            return self.responder(200, {"object": "list", "data": dados, "model": "m", "usage": {}})
        texto = {
            "Decisao": {"basta": True, "falta": "", "consulta": "", "itens": [], "versoes": []},
            "Escrita": {
                "situacao": "respondida",
                "afirmacoes": [
                    {
                        "texto": "A jornada muda.",
                        "citacoes": [{"trecho": 1, "frase": "a jornada muda no dia 15"}],
                    }
                ],
            },
            "Revisoes": {
                "afirmacoes": [{"numero": 1, "motivo": "", "essencial": True, "veredito": "sustentada"}]
            },
        }[pedido["text"]["format"]["name"]]
        conteudo = [{"type": "output_text", "text": json.dumps(texto), "annotations": []}]
        mensagem = {
            "id": "m",
            "type": "message",
            "role": "assistant",
            "status": "completed",
            "content": conteudo,
        }
        uso = {
            "input_tokens": 1,
            "output_tokens": 1,
            "total_tokens": 2,
            "input_tokens_details": {"cached_tokens": 0},
            "output_tokens_details": {"reasoning_tokens": 0},
        }
        corpo_da_resposta = {
            "id": "r",
            "object": "response",
            "created_at": 0,
            "status": "completed",
            "model": "m",
            "output": [mensagem],
            "usage": uso,
            "parallel_tool_calls": False,
            "tool_choice": "auto",
            "tools": [],
        }
        self.responder(200, corpo_da_resposta)

    def responder(self, codigo: int, corpo: dict[str, Any]) -> None:
        dados = json.dumps(corpo).encode()
        self.send_response(codigo)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(dados)))
        self.end_headers()
        self.wfile.write(dados)

    def log_message(self, *a: Any) -> None:
        pass


@pytest.fixture
def rede(aberto_ao_publico: banco.Conexao, monkeypatch: pytest.MonkeyPatch) -> Iterator[type[Rede]]:
    """O serviço de verdade, com o cliente de verdade da OpenAI, falando com um servidor desta máquina."""
    linhas = [
        Linha(5, "S-2206 – Alteração", 17),
        Linha(5, "Informações adicionais:", 23),
        Linha(5, "1. Sempre a jornada muda no dia 15.", 2),
    ]
    indexar_itens(aberto_ao_publico, montar_itens(linhas, "13.2026"), gerar_falso)
    aberto_ao_publico.commit()
    publico.publicar(aberto_ao_publico, aberto_ao_publico, {"13.2026": linhas})
    monkeypatch.setattr(servico, "_trechos_publicos", {})
    monkeypatch.setattr(servico, "_itens_publicos", {})
    servidor = ThreadingHTTPServer(("127.0.0.1", 0), Rede)
    threading.Thread(target=servidor.serve_forever, daemon=True).start()
    endereco = f"http://127.0.0.1:{servidor.server_port}"
    monkeypatch.setenv("OPENAI_BASE_URL", f"{endereco}/v1")
    monkeypatch.setenv("OPENAI_API_KEY", DA_PAGINA)
    monkeypatch.setattr(Rede, "recebidos", [])
    monkeypatch.setattr(Rede, "recusar_em", "")
    embeddings.cliente.cache_clear()
    yield Rede
    embeddings.cliente.cache_clear()
    servidor.shutdown()
    servidor.server_close()


def chaves_usadas(rede: type[Rede]) -> set[str]:
    return {autorizacao for caminho, autorizacao, _ in rede.recebidos if caminho.startswith("/v1")}


def tudo_do_banco(conexao: banco.Conexao) -> str:
    conexao.rollback()
    return str(conexao.execute("SELECT * FROM uso").fetchall())


def test_a_chave_do_visitante_paga_a_pergunta_inteira(
    rede: type[Rede], aberto_ao_publico: banco.Conexao, caplog: pytest.LogCaptureFixture
) -> None:
    execucao = servico.responder("E a jornada?", visitante="ana", chave=DO_VISITANTE)
    assert execucao["resposta"]["situacao"] == "respondida"
    assert "restam" not in execucao
    caminhos = [caminho for caminho, _, _ in rede.recebidos]
    assert caminhos == ["/v1/embeddings"] + ["/v1/responses"] * 3
    assert chaves_usadas(rede) == {f"Bearer {DO_VISITANTE}"}
    assert DO_VISITANTE not in str(execucao) + tudo_do_banco(aberto_ao_publico) + caplog.text
    # A pergunta seguinte, sem chave, volta a usar a da página e ainda tem as 5 grátis.
    assert servico.responder("E a jornada?", visitante="ana")["restam"] == 4
    assert chaves_usadas(rede) == {f"Bearer {DO_VISITANTE}", f"Bearer {DA_PAGINA}"}


@pytest.mark.parametrize("onde", ["/v1/embeddings", "/v1/responses"])
def test_chave_recusada_nao_vira_a_da_pagina_nem_aparece_no_log(
    rede: type[Rede], aberto_ao_publico: banco.Conexao, caplog: pytest.LogCaptureFixture, onde: str
) -> None:
    rede.recusar_em = onde
    with pytest.raises(servico.PedeChave, match="A OpenAI recusou a chave") as falha:
        servico.responder("E a jornada?", visitante="ana", chave=DO_VISITANTE)
    assert chaves_usadas(rede) == {f"Bearer {DO_VISITANTE}"}
    rastro_do_erro = "".join(traceback.format_exception(falha.value))
    for lugar in (caplog.text, rastro_do_erro, tudo_do_banco(aberto_ao_publico)):
        assert "visitante-0123" not in lugar
    assert "recusou a chave" in caplog.text


def test_falha_da_openai_com_a_chave_do_visitante_nao_leva_a_chave_na_excecao(rede: type[Rede]) -> None:
    rede.recusar_em = "/v1"
    visitante = DoVisitante(DO_VISITANTE)
    for chamar in (lambda: visitante.gerar(["x"], "m"), lambda: visitante.perguntar("a", "b", Decisao)):
        with pytest.raises(llm.FalhaLLM) as falha:
            chamar()
        assert "visitante-0123" not in "".join(traceback.format_exception(falha.value))


def test_com_a_chave_do_visitante_nada_vai_para_o_langfuse(
    rede: type[Rede], monkeypatch: pytest.MonkeyPatch
) -> None:
    abertas: list[bool] = []
    original = rastro.etapa

    def espiar(*a: Any, **k: Any) -> Any:
        abertas.append(rastro.ligado())
        return contextlib.nullcontext(rastro._Nada()) if rastro.ligado() else original(*a, **k)

    monkeypatch.setenv("LANGFUSE_PUBLIC_KEY", "falsa")
    monkeypatch.setenv("LANGFUSE_SECRET_KEY", "falsa")
    monkeypatch.setattr(rastro, "etapa", espiar)
    servico.responder("E a jornada?", visitante="ana", chave=DO_VISITANTE)
    assert len(abertas) == 5 and not any(abertas)
    abertas.clear()
    servico.responder("E a jornada?", visitante="ana")
    assert len(abertas) == 5 and all(abertas)


def test_chave_fora_do_formato_nao_sai_da_maquina(rede: type[Rede]) -> None:
    for errada in ("", "minha senha", "sk-curta", f"{DO_VISITANTE}\n", f"{DO_VISITANTE} x"):
        with pytest.raises(servico.PedeChave, match="não parece ser da OpenAI"):
            servico.responder("E a jornada?", visitante="ana", chave=errada)
    assert rede.recebidos == []


def test_pergunta_com_chave_propria_tem_outra_conta(
    aberto_ao_publico: banco.Conexao, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(publico, "PROPRIAS_POR_VISITANTE", 2)
    monkeypatch.setattr(publico, "PROPRIAS_POR_DIA", 3)
    monkeypatch.setattr(publico, "POR_DIA", 6)
    assert [publico.reservar(aberto_ao_publico, "ana", True)[1] for _ in range(2)] == [1, 0]
    with pytest.raises(publico.LimiteAtingido, match="as 2 perguntas"):
        publico.reservar(aberto_ao_publico, "ana", True)
    publico.reservar(aberto_ao_publico, "bia", True)
    with pytest.raises(publico.LimiteAtingido, match="para todos"):
        publico.reservar(aberto_ao_publico, "caio", True)
    # Nenhuma delas ocupou lugar entre as grátis, nem o contrário.
    assert [publico.reservar(aberto_ao_publico, "ana")[1] for _ in range(5)] == [4, 3, 2, 1, 0]
    assert publico.reservar(aberto_ao_publico, "bia")[1] == 4
    with pytest.raises(publico.LimiteAtingido, match="para todos.*use a sua chave"):
        publico.reservar(aberto_ao_publico, "bia")


def test_cota_gratis_no_fim_oferece_a_chave(rede: type[Rede], aberto_ao_publico: banco.Conexao) -> None:
    for _ in range(5):
        publico.reservar(aberto_ao_publico, "ana")
    with pytest.raises(servico.PedeChave, match="use a sua chave da OpenAI"):
        servico.responder("E a jornada?", visitante="ana")
    assert rede.recebidos == []
    assert servico.responder("E a jornada?", visitante="ana", chave=DO_VISITANTE)["resposta"]
