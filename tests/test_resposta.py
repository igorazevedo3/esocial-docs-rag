"""O fluxo da resposta com um modelo falso. Nada aqui usa a internet."""

import json
from dataclasses import replace
from pathlib import Path
from typing import Any

import pytest
from pydantic import BaseModel

from assistente import llm, rastro
from assistente.busca import Resultado
from assistente.citacao import CitacaoInvalida, achar, conferir
from assistente.itens import Item, Linha, montar_itens
from assistente.responder import CANCELADA, CONFIGS, Assistente, Cancelada, Decisao, Escrita, Revisoes
from assistente.trechos import Trecho, por_item, por_tamanho
from assistente.versao import citadas, escolher

LINHAS = [
    Linha(10, "S-2206 – Alteração", 17),
    Linha(10, "Informações adicionais:", 23),
    Linha(10, "1. O prazo de envio é o dia 15", 2),
    Linha(11, "do mês seguinte ao da “alteração” contratual.", 0),
    Linha(11, "2. O empregador deve observar o item 10.10 do S-2200.", 2),
]
BOA = "o dia 15 do mês seguinte ao"
RUIM = "o dia 20 do mês seguinte ao"


def itens(versao: str = "13.2026") -> list[Item]:
    return montar_itens(LINHAS, versao)


class BuscadorFalso:
    """Acha só o primeiro item. O segundo existe no índice, mas só chega por quem o pede."""

    def __init__(self, versao: str = "13.2026") -> None:
        self.versao = versao

    def trechos(self) -> dict[str, Trecho]:
        return {t.id: t for t in por_item(itens(self.versao))}

    def buscar(self, pergunta: str, modo: str) -> list[Resultado]:
        feitas.append((self.versao, pergunta))
        return [Resultado(next(iter(self.trechos().values())), 1, 1, None, 1)]


feitas: list[tuple[str, str]] = []


@pytest.fixture(autouse=True)
def _limpar() -> None:
    feitas.clear()


class ModeloFalso:
    """Devolve as respostas combinadas, uma por chamada, e guarda o que recebeu."""

    def __init__(self, *respostas: BaseModel | None | Exception) -> None:
        self.respostas, self.mensagens = list(respostas), []  # type: ignore[var-annotated]

    def __call__(self, instrucao: str, mensagem: str, formato: type[BaseModel]) -> tuple[Any, llm.Uso]:
        self.mensagens.append(mensagem)
        resposta = self.respostas.pop(0)
        if isinstance(resposta, Exception):
            raise resposta
        return resposta, llm.Uso("falso", 1_000_000, 500_000, 100_000, 1.0)


def escrita(*frases: str, situacao: str = "respondida", trecho: int = 1) -> Escrita:
    afirmacoes = [{"texto": f"Afirmação {f}", "citacoes": [{"trecho": trecho, "frase": f}]} for f in frases]
    return Escrita.model_validate({"situacao": situacao, "afirmacoes": afirmacoes})


def assistente(modelo: ModeloFalso) -> Assistente:
    return Assistente(lambda versao, corte: BuscadorFalso(versao), itens, modelo)  # type: ignore[arg-type,return-value]


# --- citação


def test_citacao_traz_item_pagina_e_link_do_indice() -> None:
    citacao = conferir('do mês  seguinte ao da "alteração"', por_item(itens())[0], itens())
    assert (citacao.secao, citacao.item, citacao.pagina) == ("S-2206", "1", 11)
    assert citacao.link.endswith("13-2026.pdf#page=11")
    assert citacao.frase == "do mês seguinte ao da “alteração”"


def test_maiuscula_e_ponto_final_nao_contam() -> None:
    assert achar("Observar o item 10.10.", "Deve observar o item 10.10 do S-2200.") == "observar o item 10.10"
    assert achar("observar o item. 10.10", "Deve observar o item 10.10 do S-2200.") is None


def test_achar_devolve_none_quando_muda_uma_palavra() -> None:
    assert achar("prazo é o dia 20", "O prazo é o dia 15") is None
    assert achar("", "O prazo") is None


@pytest.mark.parametrize(
    ("frase", "motivo"),
    [
        (RUIM, "não existe"),
        ("o dia 15", "curta"),
        ("contratual. 2. O empregador deve observar", "passa de um item"),
    ],
)
def test_citacao_invalida(frase: str, motivo: str) -> None:
    with pytest.raises(CitacaoInvalida, match=motivo):
        conferir(frase, por_tamanho(itens())[0], itens())


# --- fluxo


def test_citacao_inventada_e_barrada_depois_de_uma_correcao() -> None:
    modelo = ModeloFalso(escrita(RUIM), escrita(RUIM))
    execucao = assistente(modelo).perguntar("Qual é o prazo?", "melhor-busca")
    assert execucao.resposta is not None
    assert execucao.resposta.situacao == "nao_encontrada"
    assert execucao.resposta.afirmacoes == [] and execucao.resposta.citacoes == []
    assert len(modelo.mensagens) == 2


def test_correcao_mostra_o_problema_e_vale_a_segunda_resposta() -> None:
    modelo = ModeloFalso(escrita(BOA, RUIM), escrita(BOA))
    execucao = assistente(modelo).perguntar("Qual é o prazo?", "melhor-busca")
    assert "Problemas" not in modelo.mensagens[0]
    assert f'A frase "{RUIM}" não existe' in modelo.mensagens[1]
    assert execucao.resposta is not None
    assert execucao.resposta.situacao == "respondida"
    assert [c.frase for c in execucao.resposta.citacoes] == [BOA]


def test_trecho_que_nao_existe_e_resposta_sem_citacao_sao_problemas() -> None:
    sem_citacao = Escrita.model_validate(
        {"situacao": "respondida", "afirmacoes": [{"texto": "x", "citacoes": []}]}
    )
    execucao = assistente(ModeloFalso(escrita(BOA, trecho=9), sem_citacao)).perguntar(
        "Qual é o prazo?", "melhor-busca"
    )
    assert execucao.problemas == [["O trecho 9 não existe."], ['A afirmação "x" não tem citação.']]
    assert execucao.resposta is not None and execucao.resposta.situacao == "nao_encontrada"


def test_recusa_mostra_so_o_mais_proximo_que_foi_comprovado() -> None:
    execucao = assistente(ModeloFalso(escrita(BOA, RUIM, situacao="nao_encontrada"))).perguntar(
        "E a multa?", "melhor-busca"
    )
    assert execucao.resposta is not None
    assert [a.texto for a in execucao.resposta.afirmacoes] == [f"Afirmação {BOA}"]


def test_mesma_frase_em_duas_afirmacoes_vira_uma_citacao() -> None:
    execucao = assistente(ModeloFalso(escrita(BOA, BOA))).perguntar("Qual é o prazo?", "melhor-busca")
    assert execucao.resposta is not None
    assert len(execucao.resposta.citacoes) == 1
    assert [a.citacoes for a in execucao.resposta.afirmacoes] == [[1], [1]]


def test_versao_fora_da_base_nao_busca_nem_paga() -> None:
    modelo = ModeloFalso()
    execucao = assistente(modelo).perguntar("O que diz a versão 02.2024 sobre férias?", "melhor-busca")
    assert execucao.resposta is not None
    assert execucao.resposta.situacao == "versao_nao_coberta"
    assert "05.2025 e 13.2026" in execucao.resposta.aviso
    assert modelo.mensagens == [] and execucao.buscas == [] and execucao.custo_usd == 0


@pytest.mark.parametrize("segunda", [None, llm.FalhaLLM("O modelo não respondeu.")])
def test_falha_do_modelo_vira_mensagem_sem_resposta_pela_metade(segunda: Exception | None) -> None:
    execucao = assistente(ModeloFalso(escrita(BOA, RUIM), segunda)).perguntar(
        "Qual é o prazo?", "melhor-busca"
    )
    assert execucao.resposta is None
    assert execucao.erro is not None and execucao.erro.startswith("O modelo")
    assert execucao.custo_usd > 0, "o que já foi gasto continua registrado"


def test_falha_do_embedding_tambem_vira_mensagem() -> None:
    from openai import OpenAIError

    def buscador(versao: str, corte: str) -> Any:
        raise OpenAIError("chave recusada")

    execucao = Assistente(buscador, itens, ModeloFalso()).perguntar("Qual é o prazo?", "melhor-busca")
    assert execucao.resposta is None
    assert execucao.erro is not None and "Confira a chave" in execucao.erro


def test_custo_e_tokens_somam_as_duas_chamadas(tmp_path: Path) -> None:
    execucao = assistente(ModeloFalso(escrita(RUIM), escrita(BOA))).perguntar(
        "Qual é o prazo?", "melhor-busca"
    )
    # Cada chamada: 500 mil novos x 0,10 + 500 mil em cache x 0,01 + 100 mil de saída x 0,50 = 0,105
    assert execucao.custo_usd == pytest.approx(0.21)
    rastro.gravar(execucao.para_gravar(), tmp_path / "x.jsonl")
    gravada = json.loads((tmp_path / "x.jsonl").read_text("utf-8"))
    assert [c["entrada"] for c in gravada["chamadas"]] == [1_000_000, 1_000_000]
    assert gravada["buscas"][0]["trechos"][0]["vetorial"] == 1


def test_erro_da_openai_vira_falha_clara(monkeypatch: pytest.MonkeyPatch) -> None:
    from openai import OpenAIError

    class Cliente:
        @property
        def responses(self) -> Any:
            raise OpenAIError("tempo esgotado")

    monkeypatch.setattr(llm, "cliente", Cliente)
    with pytest.raises(llm.FalhaLLM, match="não respondeu"):
        llm.perguntar("", "", Escrita)


# --- agentic

DOIS = "deve observar o item 10.10 do S-2200"


def decisao(basta: bool, *itens_: tuple[str, str], versoes: tuple[str, ...] = ("13.2026",)) -> Decisao:
    pedidos = [{"secao": s, "item": i} for s, i in itens_]
    return Decisao.model_validate(
        {"basta": basta, "falta": "x", "consulta": "outros termos", "itens": pedidos, "versoes": versoes}
    )


def test_quando_basta_nao_ha_busca_extra() -> None:
    execucao = assistente(ModeloFalso(decisao(True), escrita(BOA))).perguntar("Qual é o prazo?", "agentic")
    assert len(feitas) == 1 and len(execucao.chamadas) == 2


def test_nunca_ha_mais_de_uma_busca_extra() -> None:
    """Mesmo com a decisão dizendo que falta algo e a escrita errando, a busca extra é uma só."""
    modelo = ModeloFalso(decisao(False), escrita(RUIM), escrita(RUIM))
    execucao = assistente(modelo).perguntar("Qual é o prazo?", "agentic")
    assert feitas == [("13.2026", "Qual é o prazo?"), ("13.2026", "outros termos")]
    assert len(execucao.chamadas) == 3, "uma decisão e duas escritas"


def test_busca_extra_traz_o_item_apontado_e_nao_repete_trecho() -> None:
    modelo = ModeloFalso(decisao(False, ("S-2206", "2")), escrita(DOIS, trecho=2))
    execucao = assistente(modelo).perguntar("Qual é o prazo?", "agentic")
    assert [t.origens[0].item for t in execucao.lidos] == ["1", "2"]
    assert execucao.resposta is not None and execucao.resposta.citacoes[0].item == "2"


@pytest.mark.parametrize(("basta", "quantos"), [(True, 5), (False, 10)])
def test_quando_nao_basta_le_tambem_do_6o_ao_10o_da_primeira_busca(
    monkeypatch: pytest.MonkeyPatch, basta: bool, quantos: int
) -> None:
    primeiro = por_item(itens())[0]
    achados = [Resultado(replace(primeiro, cabecalho=str(n)), n, n, None, n) for n in range(1, 13)]
    monkeypatch.setattr(
        BuscadorFalso, "buscar", lambda _, pergunta, modo: achados if pergunta == "Qual é o prazo?" else []
    )
    execucao = assistente(ModeloFalso(decisao(basta), escrita(BOA))).perguntar("Qual é o prazo?", "agentic")
    assert [t.cabecalho for t in execucao.lidos] == [str(n) for n in range(1, quantos + 1)]


def test_comparacao_faz_uma_busca_por_versao_e_cita_as_duas() -> None:
    respostas = Escrita(
        situacao="respondida", afirmacoes=[*escrita(BOA).afirmacoes, *escrita(BOA, trecho=2).afirmacoes]
    )
    execucao = assistente(ModeloFalso(decisao(True), respostas)).perguntar(
        "O que mudou entre as versões?", "agentic"
    )
    assert [v for v, _ in feitas] == ["05.2025", "13.2026"]
    assert execucao.resposta is not None
    assert [c.versao for c in execucao.resposta.citacoes] == ["05.2025", "13.2026"]


def test_busca_extra_em_outra_versao_aparece_no_aviso_e_respeita_a_versao_pedida() -> None:
    modelo = ModeloFalso(decisao(False, versoes=("05.2025",)), escrita(BOA))
    execucao = assistente(modelo).perguntar("O campo mudou de nome?", "agentic")
    assert execucao.resposta is not None and "Consultei também a versão 05.2025" in execucao.resposta.aviso
    feitas.clear()
    modelo = ModeloFalso(decisao(False, versoes=("05.2025",)), escrita(BOA))
    assistente(modelo).perguntar("O campo mudou de nome?", "agentic", "13.2026")
    assert {v for v, _ in feitas} == {"13.2026"}


@pytest.mark.parametrize("config", [c for c, x in CONFIGS.items() if not x.agentic])
def test_as_outras_configuracoes_nao_decidem_nem_comparam(config: str) -> None:
    execucao = assistente(ModeloFalso(escrita(BOA))).perguntar("Compare as duas versões", config)
    assert [v for v, _ in feitas] == ["13.2026"] and execucao.decisao is None


# --- sustentação

OUTRA = "o prazo de envio é o dia 15"


def revisao(*vereditos: bool | str, essenciais: tuple[int, ...] = (1,)) -> Revisoes:
    nomes = {True: "sustentada", False: "nao_sustentada"}
    linhas = [
        {"numero": n, "motivo": "vai além", "essencial": n in essenciais, "veredito": nomes.get(v, v)}  # type: ignore[call-overload]
        for n, v in enumerate(vereditos, 1)
    ]
    return Revisoes.model_validate({"afirmacoes": linhas})


def perguntar_conferido(*respostas: BaseModel | None) -> tuple[Any, ModeloFalso]:
    modelo = ModeloFalso(decisao(True), *respostas)
    execucao = assistente(modelo).perguntar("Qual é o prazo?", "agentic-conferido")
    assert execucao.resposta is not None, execucao.erro
    return execucao, modelo


def test_tudo_sustentado_passa_direto() -> None:
    execucao, modelo = perguntar_conferido(escrita(BOA), revisao(True))
    assert execucao.resposta.situacao == "respondida" and len(modelo.mensagens) == 3


def test_afirmacao_sem_sustentacao_volta_uma_vez_com_o_motivo() -> None:
    execucao, modelo = perguntar_conferido(
        escrita(BOA, OUTRA), revisao(True, False), escrita(BOA), revisao(True)
    )
    assert "vai além" in modelo.mensagens[3]
    assert len(execucao.resposta.afirmacoes) == 1 and len(execucao.chamadas) == 5


def test_na_segunda_falha_corta_e_refaz_os_numeros() -> None:
    execucao, _ = perguntar_conferido(
        escrita(BOA), revisao(False), escrita(BOA, OUTRA, BOA), revisao(True, False, True)
    )
    assert execucao.resposta.situacao == "respondida"
    assert [a.citacoes for a in execucao.resposta.afirmacoes] == [[1], [1]]
    assert [c.frase for c in execucao.resposta.citacoes] == [BOA]


def test_sem_a_parte_essencial_vira_recusa() -> None:
    execucao, _ = perguntar_conferido(escrita(BOA), revisao(False), escrita(BOA, OUTRA), revisao(False, True))
    assert execucao.resposta.situacao == "nao_encontrada"


@pytest.mark.parametrize(
    ("essenciais", "ficam", "situacao"),
    [((1,), 1, "respondida"), ((1, 2), 2, "respondida"), ((2,), 1, "nao_encontrada")],
)
def test_falta_de_detalhe_so_corta_o_que_e_extra(
    essenciais: tuple[int, ...], ficam: int, situacao: str
) -> None:
    primeira = "falta_detalhe" if 1 in essenciais else True
    segunda = "falta_detalhe" if situacao == "respondida" else False
    execucao, _ = perguntar_conferido(
        escrita(BOA), revisao(False), escrita(BOA, OUTRA), revisao(primeira, segunda, essenciais=essenciais)
    )
    assert len(execucao.resposta.afirmacoes) == ficam and execucao.resposta.situacao == situacao
    if 1 in essenciais:
        assert execucao.resposta.afirmacoes[0].ressalva == "vai além", "o que falta aparece na resposta"


def test_correcao_com_citacao_inventada_usa_a_primeira_versao_limpa() -> None:
    execucao, modelo = perguntar_conferido(escrita(BOA, OUTRA), revisao(True, False), escrita(RUIM))
    assert execucao.resposta.situacao == "respondida"
    assert [a.texto for a in execucao.resposta.afirmacoes] == [f"Afirmação {BOA}"]
    assert len(modelo.mensagens) == 4, "a versão limpa não é revisada de novo"


@pytest.mark.parametrize(
    "correcao",
    [(escrita(BOA), revisao(False)), (escrita(situacao="nao_encontrada"),)],
    ids=["cortada", "recusa"],
)
def test_correcao_que_vira_recusa_perde_para_a_primeira_versao(correcao: tuple[BaseModel, ...]) -> None:
    execucao, _ = perguntar_conferido(escrita(BOA, OUTRA), revisao(True, False), *correcao)
    assert execucao.resposta.situacao == "respondida"
    assert [a.texto for a in execucao.resposta.afirmacoes] == [f"Afirmação {BOA}"]


def test_terceira_tentativa_so_na_configuracao_que_a_permite() -> None:
    modelo = ModeloFalso(
        decisao(True), escrita(BOA), revisao(False), escrita(BOA), revisao(False), escrita(BOA), revisao(True)
    )
    execucao = assistente(modelo).perguntar("Qual é o prazo?", "agentic-conferido-3")
    assert execucao.resposta is not None and execucao.resposta.situacao == "respondida"
    assert len(execucao.problemas) == 3


def test_recusa_corta_sem_pagar_correcao_e_revisao_esquecida_nao_vale() -> None:
    execucao, modelo = perguntar_conferido(escrita(BOA, OUTRA, situacao="nao_encontrada"), revisao(True))
    assert len(execucao.resposta.afirmacoes) == 1 and len(modelo.mensagens) == 3


# --- versão


@pytest.mark.parametrize(
    ("pergunta", "esperadas"),
    [
        ("Qual é o prazo do S-2299?", []),
        ("Para a competência 06/2026, que código uso?", []),
        ("Admiti em 10/12/2026. E em 30.06.2026?", []),
        ("Pela versão 05.2025, o que eu fazia?", ["05.2025"]),
        ("O que mudou entre as versões 05.2025 e 13.2026?", ["05.2025", "13.2026"]),
        ("Mudou da versão 05.2025 para a 13.2026?", ["05.2025", "13.2026"]),
        ("O que diz a NO 7/2025?", ["07.2025"]),
        ("No manual S-1.2, qual é o prazo?", ["S-1.2"]),
        ("No MOS S-1.3, qual é o prazo?", []),
    ],
)
def test_versoes_citadas(pergunta: str, esperadas: list[str]) -> None:
    assert citadas(pergunta) == esperadas


def test_versao_escolhida_e_aviso() -> None:
    assert escolher("Qual é o prazo?").versoes == ("13.2026",)
    assert "02/12/2026" in escolher("Qual é o prazo?").aviso
    assert escolher("Compare as versões 05.2025 e 13.2026").aviso.startswith("A pergunta cita mais de uma")
    assert escolher("Qual é o prazo?", "05.2025").versoes == ("05.2025",)


# --- Langfuse


def test_sem_as_chaves_o_langfuse_nao_e_carregado(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("LANGFUSE_PUBLIC_KEY", raising=False)
    monkeypatch.setitem(__import__("sys").modules, "langfuse", None)
    with rastro.etapa("pergunta") as etapa:
        etapa.update(output="x")
    rastro.enviar()


# --- avisos de andamento


def test_avisa_cada_etapa_antes_de_ela_comecar() -> None:
    vistas: list[tuple[str, int]] = []
    modelo = ModeloFalso(escrita(BOA))
    assistente(modelo).perguntar(
        "Qual é o prazo?", "melhor-busca", avisar=lambda e: vistas.append((e, len(modelo.mensagens)))
    )
    assert vistas == [("entender", 0), ("buscar", 0), ("escrever", 0), ("conferir", 1)]


def test_cancelar_impede_a_proxima_chamada_e_guarda_o_registro() -> None:
    def avisar(etapa: str) -> None:
        if etapa == "escrever":
            raise Cancelada

    modelo = ModeloFalso(escrita(BOA))
    execucao = assistente(modelo).perguntar("Qual é o prazo?", "melhor-busca", avisar=avisar)
    assert modelo.mensagens == [] and execucao.resposta is None
    assert execucao.erro == CANCELADA and len(execucao.buscas) == 1


def test_recusa_diz_que_consultou_e_nao_que_respondeu() -> None:
    execucao = assistente(ModeloFalso(escrita(situacao="nao_encontrada"))).perguntar("x", "melhor-busca")
    assert execucao.resposta is not None and execucao.resposta.aviso.startswith("Consultei a versão")
