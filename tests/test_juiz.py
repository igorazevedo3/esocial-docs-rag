"""As regras que transformam o que o juiz viu em nota, sem chamar nenhum modelo."""

import json
from pathlib import Path
from typing import Any

import pytest

from evals import juiz
from evals.conferir import concordancias, julgar_por_fato, sortear
from evals.juiz import Avaliacao, nota_final
from evals.relatorio_resposta import vencedora
from evals.resposta import uma_por_linha

COM_FONTE = {"fontes": [{}], "deve_conter": ["a", "b"]}
SEM_FONTE: dict[str, Any] = {"por_que": "não existe"}


def avaliacao(*fatos: bool, **campos: Any) -> Avaliacao:
    base = {
        "erro_critico": False,
        "afirmacoes": [],
        "inventou": False,
        "regra_errada": False,
        "explicacao": "",
    }
    return Avaliacao.model_validate(
        base | {"fatos": [{"ok": f, "justificativa": ""} for f in fatos]} | campos
    )


@pytest.mark.parametrize(
    ("caso", "situacao", "dada", "certa", "suspeitas"),
    [
        (COM_FONTE, "respondida", avaliacao(True, True), True, []),
        (COM_FONTE, "respondida", avaliacao(True, False), False, []),
        (COM_FONTE, "respondida", avaliacao(True), False, []),  # o juiz esqueceu um fato
        (COM_FONTE, "nao_encontrada", avaliacao(True, True), False, []),
        (COM_FONTE, "respondida", avaliacao(True, True, erro_critico=True), False, ["regra_errada"]),
        (SEM_FONTE, "nao_encontrada", avaliacao(), True, []),
        (SEM_FONTE, "versao_nao_coberta", avaliacao(), True, []),
        (SEM_FONTE, "nao_encontrada", avaliacao(inventou=True), False, ["inventou"]),
        (SEM_FONTE, "respondida", avaliacao(), False, ["inventou"]),
    ],
)
def test_nota_final(
    caso: dict[str, Any], situacao: str, dada: Avaliacao, certa: bool, suspeitas: list[str]
) -> None:
    assert nota_final(caso, situacao, dada) == {"certa": certa, "suspeitas": suspeitas}


def linha(config: str, certas: int, custo: float) -> dict[str, Any]:
    return {"config": config, "certas": certas, "custo_medio_usd": custo}


def test_vencedora_segue_a_regra() -> None:
    a, b, c = linha("a", 24, 3), linha("b", 22, 2), linha("c", 21, 1)
    assert vencedora([a, b, c], set()) is b, "b empata com a, por 2 perguntas, e é mais barata"
    assert vencedora([a, c], set()) is a, "3 perguntas não é empate"
    assert vencedora([a, b, c], {"a", "b"}) is c, "trava confirmada elimina"
    assert vencedora([a, c], {"a", "c"}) is a, "se todas violam, a regra vale entre todas"


def test_sorteio_tem_as_duas_notas_e_nao_repete_pergunta() -> None:
    notas = {
        "linhas": [
            {"config": c, "notas": [{"id": f"P{i}", "certa": i % 2 == 0} for i in range(32)]} for c in "ab"
        ]
    }
    escolhidas = sortear(notas)
    assert escolhidas == sortear(notas)
    assert len({id_ for _, id_ in escolhidas}) == 15
    assert sum(int(id_[1:]) % 2 for _, id_ in escolhidas) == 7


def test_conferencia_repetida_traz_outras_respostas() -> None:
    notas = {
        "linhas": [
            {"config": c, "notas": [{"id": f"P{i}", "certa": i % 2 == 0} for i in range(32)]} for c in "ab"
        ]
    }
    antes = {f"{c} {i}" for c, i in sortear(notas)}
    depois = {f"{c} {i}" for c, i in sortear(notas, frozenset(antes))}
    assert len(depois) == 15 and not antes & depois


@pytest.mark.parametrize(("respostas", "certa"), [([True, True], True), ([True, False], False)])
def test_igor_e_o_juiz_seguem_a_mesma_regra(respostas: list[bool], certa: bool) -> None:
    teclas = iter(respostas)
    assert julgar_por_fato(COM_FONTE, "respondida", lambda _: next(teclas))["certa"] is certa
    assert julgar_por_fato(SEM_FONTE, "nao_encontrada", lambda _: False)["certa"] is True


def test_concordancias() -> None:
    notas = {
        "linhas": [{"config": "a", "notas": [{"id": "P1", "certa": True}, {"id": "P2", "certa": False}]}]
    }
    conferidas = {"a P1": {"certa": True}, "a P2": {"certa": True}}
    assert concordancias(conferidas, notas) == (1, ["a P2"])


def test_uma_pergunta_por_linha_nao_muda_o_conteudo() -> None:
    saida = {
        "data": "x",
        "linhas": [{"config": "a", "perguntas": [{"id": i, "t": "ação"} for i in range(12)]}],
    }
    assert json.loads(uma_por_linha(saida)) == saida


def test_nota_ja_paga_nao_e_pedida_de_novo(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    pedidas: list[str] = []

    def falso(caso: dict[str, Any], execucao: dict[str, Any], lidos: list[Any]) -> dict[str, Any]:
        pedidas.append(caso["id"])
        return {"certa": True}

    monkeypatch.setattr(juiz, "julgar", falso)
    for _ in range(2):
        nota = juiz.julgar_guardando("agentic D01", tmp_path / "x.parcial", {"id": "D01"}, {}, [])
        assert nota == {"certa": True}
    assert pedidas == ["D01"]


def test_custo_da_chamada_do_ragas_usa_o_preco_do_modo() -> None:
    uso = {"prompt_tokens": 1_000_000, "completion_tokens": 200_000}
    assert juiz.custo_da_chamada({"usage": uso, "service_tier": "flex"}) == pytest.approx(1.0)
    assert juiz.custo_da_chamada({"usage": uso, "service_tier": "default"}) == pytest.approx(2.0)
    assert juiz.custo_da_chamada({}) == 0
