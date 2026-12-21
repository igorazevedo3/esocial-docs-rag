"""Confere a leitura nos PDFs de verdade. Pula quando eles não foram baixados, como no CI."""

import pytest

from assistente.fontes import FONTES
from assistente.itens import montar_itens
from assistente.leitura import itens_do_manual
from evals.leitura import conferir_gabarito, eventos_faltando, quebras_de_numeracao, travessias_de_pagina

pytestmark = pytest.mark.skipif(
    not all(f.pdf.exists() for f in FONTES.values()),
    reason="PDFs não baixados. Rode: uv run python -m assistente ler",
)


@pytest.mark.parametrize("versao", FONTES)
def test_acha_todos_os_eventos_do_sumario(versao: str) -> None:
    assert eventos_faltando(versao) == set()


def test_processo_trabalhista_tem_duas_secoes() -> None:
    secoes = {i.secao for i in itens_do_manual("13.2026") if i.evento == "S-2500"}
    assert secoes == {"S-2500 (Justiça do Trabalho, CCP ou Ninter)", "S-2500 (Justiça Comum)"}


def test_frases_do_gabarito_estao_no_item_e_na_pagina() -> None:
    total, erros = conferir_gabarito()
    assert total > 0
    assert erros == []


@pytest.mark.parametrize("versao", FONTES)
def test_quebras_de_numeracao_sao_as_do_proprio_manual(versao: str) -> None:
    quebras = [(i.evento, i.item) for i, _ in quebras_de_numeracao(itens_do_manual(versao))]
    assert quebras == [("S-1202", "9"), ("S-2200", "2.4"), ("S-2500", "2.1")]


@pytest.mark.parametrize("versao", FONTES)
def test_nenhuma_linha_do_corpo_se_perde(versao: str) -> None:
    itens = itens_do_manual(versao)
    linhas = [x for i in itens for x in i.linhas]
    assert sum(len(i.linhas) for i in montar_itens(linhas, versao)) == len(linhas)
    assert all(i.texto for i in itens)


@pytest.mark.parametrize("versao", FONTES)
def test_recupera_itens_com_numero_sem_negrito(versao: str) -> None:
    achados = [i.item for i in itens_do_manual(versao) if i.evento == "S-1202" and i.item.startswith("1.7.")]
    assert achados == ["1.7.1", "1.7.2", "1.7.3", "1.7.4", "1.7.5", "1.7.6"]


@pytest.mark.parametrize("versao", FONTES)
def test_glossario_fica_no_anexo(versao: str) -> None:
    itens = itens_do_manual(versao)
    assert [i.item for i in itens if i.evento == "S-8299"][-1] == "1.5"
    assert "Agentes nocivos" in {i.item for i in itens if i.secao == "Anexo I"}


@pytest.mark.parametrize("versao", FONTES)
def test_numero_da_pagina_nao_entra_no_texto(versao: str) -> None:
    vezes, sujas = travessias_de_pagina(itens_do_manual(versao))
    assert vezes > 200
    assert sujas == 0
