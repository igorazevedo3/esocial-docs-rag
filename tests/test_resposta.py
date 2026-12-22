"""O fluxo da resposta com um modelo falso. Nada aqui usa a internet."""

import json
from pathlib import Path
from typing import Any

import pytest
from pydantic import BaseModel

from assistente import llm, rastro
from assistente.busca import Resultado
from assistente.citacao import CitacaoInvalida, achar, conferir
from assistente.itens import Item, Linha, montar_itens
from assistente.responder import Assistente, Escrita
from assistente.trechos import por_item, por_tamanho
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
    def buscar(self, pergunta: str, modo: str) -> list[Resultado]:
        return [Resultado(t, i, i, None, i) for i, t in enumerate(por_item(itens()), 1)]


class ModeloFalso:
    """Devolve as respostas combinadas, uma por chamada, e guarda o que recebeu."""

    def __init__(self, *respostas: Escrita | None | Exception) -> None:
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
    return Assistente(lambda versao, corte: BuscadorFalso(), itens, modelo)  # type: ignore[arg-type,return-value]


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
    execucao = assistente(modelo).perguntar("Qual é o prazo?")
    assert execucao.resposta is not None
    assert execucao.resposta.situacao == "nao_encontrada"
    assert execucao.resposta.afirmacoes == [] and execucao.resposta.citacoes == []
    assert len(modelo.mensagens) == 2


def test_correcao_mostra_o_problema_e_vale_a_segunda_resposta() -> None:
    modelo = ModeloFalso(escrita(BOA, RUIM), escrita(BOA))
    execucao = assistente(modelo).perguntar("Qual é o prazo?")
    assert "Problemas" not in modelo.mensagens[0]
    assert f'A frase "{RUIM}" não existe' in modelo.mensagens[1]
    assert execucao.resposta is not None
    assert execucao.resposta.situacao == "respondida"
    assert [c.frase for c in execucao.resposta.citacoes] == [BOA]


def test_trecho_que_nao_existe_e_resposta_sem_citacao_sao_problemas() -> None:
    sem_citacao = Escrita.model_validate(
        {"situacao": "respondida", "afirmacoes": [{"texto": "x", "citacoes": []}]}
    )
    execucao = assistente(ModeloFalso(escrita(BOA, trecho=9), sem_citacao)).perguntar("Qual é o prazo?")
    assert execucao.problemas == [["O trecho 9 não existe."], ['A afirmação "x" não tem citação.']]
    assert execucao.resposta is not None and execucao.resposta.situacao == "nao_encontrada"


def test_recusa_mostra_so_o_mais_proximo_que_foi_comprovado() -> None:
    execucao = assistente(ModeloFalso(escrita(BOA, RUIM, situacao="nao_encontrada"))).perguntar("E a multa?")
    assert execucao.resposta is not None
    assert [a.texto for a in execucao.resposta.afirmacoes] == [f"Afirmação {BOA}"]


def test_mesma_frase_em_duas_afirmacoes_vira_uma_citacao() -> None:
    execucao = assistente(ModeloFalso(escrita(BOA, BOA))).perguntar("Qual é o prazo?")
    assert execucao.resposta is not None
    assert len(execucao.resposta.citacoes) == 1
    assert [a.citacoes for a in execucao.resposta.afirmacoes] == [[1], [1]]


def test_versao_fora_da_base_nao_busca_nem_paga() -> None:
    modelo = ModeloFalso()
    execucao = assistente(modelo).perguntar("O que diz a versão 02.2024 sobre férias?")
    assert execucao.resposta is not None
    assert execucao.resposta.situacao == "versao_nao_coberta"
    assert "05.2025 e 13.2026" in execucao.resposta.aviso
    assert modelo.mensagens == [] and execucao.resultados is None and execucao.custo_usd == 0


@pytest.mark.parametrize("segunda", [None, llm.FalhaLLM("O modelo não respondeu.")])
def test_falha_do_modelo_vira_mensagem_sem_resposta_pela_metade(segunda: Exception | None) -> None:
    execucao = assistente(ModeloFalso(escrita(BOA, RUIM), segunda)).perguntar("Qual é o prazo?")
    assert execucao.resposta is None
    assert execucao.erro is not None and execucao.erro.startswith("O modelo")
    assert execucao.custo_usd > 0, "o que já foi gasto continua registrado"


def test_falha_do_embedding_tambem_vira_mensagem() -> None:
    from openai import OpenAIError

    def buscador(versao: str, corte: str) -> Any:
        raise OpenAIError("chave recusada")

    execucao = Assistente(buscador, itens, ModeloFalso()).perguntar("Qual é o prazo?")
    assert execucao.resposta is None
    assert execucao.erro is not None and "Confira a chave" in execucao.erro


def test_custo_e_tokens_somam_as_duas_chamadas(tmp_path: Path) -> None:
    execucao = assistente(ModeloFalso(escrita(RUIM), escrita(BOA))).perguntar("Qual é o prazo?")
    # Cada chamada: 500 mil novos x 0,10 + 500 mil em cache x 0,01 + 100 mil de saída x 0,50 = 0,105
    assert execucao.custo_usd == pytest.approx(0.21)
    rastro.gravar(execucao.para_gravar(), tmp_path / "x.jsonl")
    gravada = json.loads((tmp_path / "x.jsonl").read_text("utf-8"))
    assert [c["entrada"] for c in gravada["chamadas"]] == [1_000_000, 1_000_000]
    assert gravada["trechos"][0]["vetorial"] == 1


def test_erro_da_openai_vira_falha_clara(monkeypatch: pytest.MonkeyPatch) -> None:
    from openai import OpenAIError

    class Cliente:
        @property
        def responses(self) -> Any:
            raise OpenAIError("tempo esgotado")

    monkeypatch.setattr(llm, "cliente", Cliente)
    with pytest.raises(llm.FalhaLLM, match="não respondeu"):
        llm.perguntar("", "", Escrita)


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
    assert escolher("Qual é o prazo?").versao == "13.2026"
    assert "02/12/2026" in escolher("Qual é o prazo?").aviso
    assert escolher("Compare as versões 05.2025 e 13.2026").aviso.startswith("A pergunta cita mais de uma")
    assert escolher("Qual é o prazo?", "05.2025").versao == "05.2025"


# --- Langfuse


def test_sem_as_chaves_o_langfuse_nao_e_carregado(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("LANGFUSE_PUBLIC_KEY", raising=False)
    monkeypatch.setitem(__import__("sys").modules, "langfuse", None)
    with rastro.etapa("pergunta") as etapa:
        etapa.update(output="x")
    rastro.enviar()
