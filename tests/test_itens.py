"""Regras de montagem dos itens, com linhas inventadas que imitam o manual."""

from assistente.itens import Item, Linha, eventos_do_sumario, montar_itens, pagina_do_trecho, vem_depois


def linha(texto: str, negrito: int = 0, pagina: int = 10, tabela: bool = False) -> Linha:
    return Linha(pagina=pagina, texto=texto, negrito=negrito, tabela=tabela)


def titulo(texto: str, pagina: int = 10) -> Linha:
    return linha(texto, negrito=len(texto.replace(" ", "")), pagina=pagina)


def achar(itens: list[Item], secao: str, item: str) -> Item:
    achados = [i for i in itens if i.secao == secao and i.item == item]
    assert len(achados) == 1, f"{secao} {item}: {len(achados)}"
    return achados[0]


def evento(*linhas: Linha) -> list[Linha]:
    return [titulo("CAPÍTULO III – ORIENTAÇÃO ESPECÍFICA POR EVENTO"), *linhas]


def test_separa_blocos_e_itens_numerados() -> None:
    itens = montar_itens(
        evento(
            titulo("S-2206 – Alteração de Contrato de Trabalho"),
            linha("Conceito: registra as alterações do contrato.", 9),
            linha("Prazo de envio: até o dia 15.", 13),
            titulo("Informações adicionais:"),
            titulo("1. Assuntos gerais"),
            linha("1.1. Este evento atualiza o vínculo", 4),
            linha("identificado pelo CPF."),
            linha("1.2. Não corrige erros.", 4),
        ),
        "x",
    )
    assert achar(itens, "S-2206", "Conceito").texto == "Conceito: registra as alterações do contrato."
    assert achar(itens, "S-2206", "Prazo de envio").bloco == "Prazo de envio"
    um = achar(itens, "S-2206", "1.1")
    assert um.texto == "1.1. Este evento atualiza o vínculo identificado pelo CPF."
    assert um.bloco == "Informações adicionais"
    assert um.titulo == "Assuntos gerais"


def test_codigo_de_evento_no_meio_do_texto_nao_abre_secao() -> None:
    itens = montar_itens(
        evento(
            titulo("S-2190 – Registro Preliminar"),
            titulo("Informações adicionais:"),
            linha("1.1. A correção pode ser feita diretamente nos eventos", 4),
            linha("S-2200 – ou S-2300, conforme o caso."),
        ),
        "x",
    )
    assert {i.evento for i in itens} == {None, "S-2190"}
    assert achar(itens, "S-2190", "1.1").texto.endswith("nos eventos S-2200 – ou S-2300, conforme o caso.")


def test_numero_sem_negrito_no_meio_da_frase_nao_abre_item() -> None:
    itens = montar_itens(
        evento(
            titulo("S-1200 – Remuneração"),
            titulo("Informações adicionais:"),
            linha("1.1. O prazo é o do item", 4),
            linha("1.2. Nesse caso, há exceção no item 9 e também em"),
            linha("1.2. da norma citada."),
        ),
        "x",
    )
    assert [i.item for i in itens if i.item[0].isdigit()] == ["1.1"]


def test_evento_repetido_vira_duas_secoes() -> None:
    itens = montar_itens(
        evento(
            titulo("S-2500 - Processo Trabalhista (Justiça do Trabalho, CCP ou Ninter)"),
            linha("Conceito: Justiça do Trabalho.", 9),
            titulo("S-2500 - Processo Trabalhista (Justiça Comum)"),
            linha("Conceito: Justiça Comum.", 9),
        ),
        "x",
    )
    assert achar(itens, "S-2500 (Justiça Comum)", "Conceito").evento == "S-2500"
    achar(itens, "S-2500 (Justiça do Trabalho, CCP ou Ninter)", "Conceito")


def test_frase_atravessa_pagina_sem_o_numero_da_pagina() -> None:
    itens = montar_itens(
        evento(
            titulo("S-2206 – Alteração", pagina=239),
            titulo("Informações adicionais:", pagina=239),
            linha("2.1. A alteração deve ser informada", 4, pagina=239),
            linha("239", pagina=239),
            linha("mediante o envio deste evento.", pagina=240),
        ),
        "x",
    )
    item = achar(itens, "S-2206", "2.1")
    assert item.texto == "2.1. A alteração deve ser informada mediante o envio deste evento."
    assert (item.pagina_inicial, item.pagina_final) == (239, 240)


def test_junta_codigo_partido_no_fim_da_linha() -> None:
    itens = montar_itens(
        evento(
            titulo("S-2200 – Admissão"),
            linha("Conceito: enviar o S-", 9),
            linha("2200 antes – ou"),
            linha("depois."),
        ),
        "x",
    )
    assert achar(itens, "S-2200", "Conceito").texto == "Conceito: enviar o S-2200 antes – ou depois."


def test_numero_dentro_de_tabela_nao_abre_item() -> None:
    itens = montar_itens(
        evento(
            titulo("S-2230 – Afastamento"),
            titulo("Informações adicionais:"),
            linha("2.1. Siga o quadro:", 4),
            linha("1 | Acidente | Obrigatória", 1, tabela=True),
            linha("3 | Doença | Ver item 5.1", 1, tabela=True),
        ),
        "x",
    )
    item = achar(itens, "S-2230", "2.1")
    assert item.tem_tabela
    assert item.texto == "2.1. Siga o quadro:\n1 | Acidente | Obrigatória\n3 | Doença | Ver item 5.1"


def test_capitulos_e_sumario() -> None:
    sumario = [
        titulo("CAPÍTULO III – ORIENTAÇÃO ESPECÍFICA POR EVENTO ........ 91", pagina=2),
        titulo("S-1000 – Informações do Empregador ........ 91", pagina=2),
        titulo("S-1005 – Tabela de Estabelecimentos ........ 97", pagina=2),
    ]
    corpo = [
        titulo("CAPÍTULO I – INFORMAÇÕES GERAIS", pagina=7),
        titulo("1. Apresentação", pagina=7),
        linha("O eSocial é um projeto.", pagina=7),
        titulo("CAPÍTULO II – INFORMAÇÕES TÉCNICAS", pagina=80),
        titulo("1. Orientações", pagina=80),
        linha("1.1. Regras de preenchimento.", 4, pagina=80),
    ]
    assert eventos_do_sumario(sumario + corpo) == ["S-1000", "S-1005"]
    itens = montar_itens(sumario + corpo, "x")
    assert achar(itens, "Capítulo I", "1").texto == "1. Apresentação O eSocial é um projeto."
    assert achar(itens, "Capítulo II", "1.1").evento is None
    assert all(i.pagina_inicial >= 7 for i in itens)


def test_numeros_que_nao_sao_de_item() -> None:
    itens = montar_itens(
        evento(
            titulo("S-1200 – Remuneração"),
            titulo("Informações adicionais:"),
            linha("1.1. Veja os casos:", 4),
            linha("1 - Produtor rural", 2),
            linha("02. Uma convenção coletiva", 3),
            linha("1.146/70 é o número do decreto", 8),
            linha("2.13º salário", 2),
            titulo("10. 13º salário"),
        ),
        "x",
    )
    assert [i.item for i in itens if i.item[0].isdigit()] == ["1.1", "10"]


def test_numero_sozinho_na_linha_antes_de_tabela() -> None:
    itens = montar_itens(
        evento(
            titulo("S-1260 – Comercialização"),
            linha("1.1. Agrupadas por tipo:", 4),
            linha("1.2.", 4),
            linha("IndComerc | Descrição", tabela=True),
        ),
        "x",
    )
    assert achar(itens, "S-1260", "1.2").texto == "1.2.\nIndComerc | Descrição"


def test_pagina_do_trecho() -> None:
    itens = montar_itens(
        evento(
            linha("1.1. Começa aqui", 4, pagina=11),
            linha("e termina", pagina=11),
            linha("na outra página.", pagina=12),
        ),
        "x",
    )
    item = achar(itens, "Capítulo III", "1.1")
    assert pagina_do_trecho(item, "Começa aqui e termina na outra") == 11
    assert pagina_do_trecho(item, "na outra página") == 12
    assert pagina_do_trecho(item, "não está aqui") is None


def test_numero_sem_negrito_abre_item_quando_e_o_proximo() -> None:
    itens = montar_itens(
        evento(
            titulo("S-2299 – Desligamento"),
            titulo("Informações adicionais:"),
            linha("1.5. Rendimentos acumulados", 4),
            linha("1.5.1. Considere como RRA o que for pago."),
            linha("18.12. do evento S-1200."),
            linha("1.5.2 Informe em separado."),
            linha("1.6. Outros declarantes.", 4),
        ),
        "x",
    )
    assert [i.item for i in itens if i.item[0].isdigit()] == ["1.5", "1.5.1", "1.5.2", "1.6"]


def test_ordem_dos_numeros() -> None:
    assert vem_depois([1, 5, 1], [1, 5])
    assert vem_depois([1, 6], [1, 5, 6])
    assert vem_depois([2], [1, 5, 6])
    assert not vem_depois([1, 5, 3], [1, 5, 1])
    assert not vem_depois([18, 12], [7, 1])


def test_conceito_solto_no_capitulo_nao_abre_bloco() -> None:
    itens = montar_itens(
        [
            titulo("CAPÍTULO I – INFORMAÇÕES GERAIS"),
            titulo("21. Assuntos gerais"),
            linha("Conceito: pessoa física que explora atividade.", 9),
        ],
        "x",
    )
    assert [i.item for i in itens] == ["Abertura", "21"]


def test_glossario_e_anexos_nao_ficam_no_ultimo_evento() -> None:
    itens = montar_itens(
        evento(
            titulo("S-8299 – Baixa Judicial"),
            titulo("Informações adicionais:"),
            linha("1.1. Uso do Judiciário.", 4),
            titulo("Anexo I – Glossário"),
            linha("Agentes nocivos: são os encontrados no ambiente", 15),
            linha("de trabalho."),
            linha("Declarante: os obrigados ao eSocial.", 11),
            titulo("Anexo II – Tabela de correspondência"),
            linha("01 | Empregado", tabela=True),
        ),
        "x",
    )
    assert achar(itens, "S-8299", "1.1").texto == "1.1. Uso do Judiciário."
    termo = achar(itens, "Anexo I", "Agentes nocivos")
    assert termo.texto == "Agentes nocivos: são os encontrados no ambiente de trabalho."
    assert termo.evento is None
    assert achar(itens, "Anexo II", "Abertura").tem_tabela
