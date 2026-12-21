"""Os dois jeitos de cortar, com um manual inventado."""

from assistente.itens import Linha, montar_itens
from assistente.trechos import MAXIMO, SOBREPOSICAO, Trecho, por_item, por_tamanho


def titulo(texto: str, pagina: int = 10) -> Linha:
    return Linha(pagina, texto, len(texto))


def regra(numero: str, palavras: int, pagina: int) -> list[Linha]:
    """Um item de 10 palavras por linha. Cada linha termina uma frase."""
    linhas = [Linha(pagina, f"{numero}. Regra" + " palavra" * 7 + " fim.", len(numero) + 1)]
    return linhas + [Linha(pagina, "Mais" + " palavra" * 8 + f" f{i}.") for i in range(palavras // 10 - 1)]


MANUAL = montar_itens(
    [
        titulo("S-2200 – Admissão"),
        Linha(10, "Conceito: a admissão.", 9),
        titulo("Informações adicionais:"),
        titulo("1. Assuntos gerais"),
        *regra("1.1", 30, 10),
        titulo("2. Jornada", 11),
        titulo("2.1. Turnos", 11),
        *regra("2.1.1", 700, 11),
        *regra("2.2", 30, 12),
        titulo("3. Outros", 13),
        *regra("3.1", 30, 13),
    ],
    "x",
)


def do_item(trechos: list[Trecho], item: str) -> list[Trecho]:
    return [t for t in trechos if item in [o.item for o in t.origens]]


def test_por_item_poe_os_titulos_no_cabecalho() -> None:
    trechos = por_item(MANUAL)
    base = "S-2200 – Admissão > Informações adicionais"
    assert do_item(trechos, "Conceito")[0].cabecalho == "S-2200 – Admissão > Conceito"
    assert do_item(trechos, "1.1")[0].cabecalho == f"{base} > 1. Assuntos gerais"
    assert do_item(trechos, "2.1.1")[0].cabecalho == f"{base} > 2. Jornada > 2.1. Turnos"
    assert do_item(trechos, "2.2")[0].cabecalho == f"{base} > 2. Jornada"
    assert do_item(trechos, "3.1")[0].cabecalho == f"{base} > 3. Outros"


def test_por_item_nao_cria_trecho_so_com_titulo() -> None:
    trechos = por_item(MANUAL)
    assert not do_item(trechos, "2") and not do_item(trechos, "2.1") and not do_item(trechos, "Abertura")


def test_item_longo_e_dividido_no_fim_de_uma_frase() -> None:
    partes = do_item(por_item(MANUAL), "2.1.1")
    assert len(partes) == 3
    assert all(len(p.texto.split()) <= MAXIMO and p.texto.endswith(".") for p in partes)
    assert partes[1].cabecalho.endswith("2.1.1 (continuação)")
    [original] = [i for i in MANUAL if i.item == "2.1.1"]
    assert " ".join(p.texto for p in partes) == original.texto


def test_por_tamanho_repete_o_fim_do_trecho_anterior() -> None:
    primeiro, segundo = por_tamanho(MANUAL)[:2]
    assert MAXIMO - 10 <= len(primeiro.texto.split()) <= MAXIMO
    repetido = " ".join(primeiro.texto.split()[-SOBREPOSICAO:])
    assert segundo.texto.startswith(repetido)


def test_trecho_por_tamanho_traz_todos_os_itens_que_cobre() -> None:
    primeiro = por_tamanho(MANUAL)[0]
    assert [o.item for o in primeiro.origens][:4] == ["Abertura", "Conceito", "Informações adicionais", "1"]
    assert {o.item: o.pagina for o in primeiro.origens}["2.1.1"] == 11


def test_id_muda_so_quando_o_conteudo_muda() -> None:
    a, b = por_item(MANUAL), por_item(MANUAL)
    assert [t.id for t in a] == [t.id for t in b]
    assert len({t.id for t in a}) == len(a)
