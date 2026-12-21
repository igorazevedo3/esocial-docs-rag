"""Transforma as linhas do manual em itens que dá para citar.

O manual tem um padrão visual: títulos e números de item saem em negrito. Por isso, um "S-2200" ou um "1.2"
no começo da linha costuma abrir uma seção ou um item só quando está em negrito.

A exceção são os números de item sem negrito, comuns no terceiro nível ("1.5.1"). Eles só valem quando são o
próximo da sequência, começam uma frase e a linha anterior não termina citando um item.
"""

import re
from collections.abc import Iterable
from dataclasses import dataclass, field

GLOSSARIO = "Anexo I"
BLOCOS = ("Conceito", "Quem está obrigado", "Prazo de envio", "Pré-requisitos", "Informações adicionais")

_CAPITULO = re.compile(r"^CAPÍTULO (I{1,3})\b")
_EVENTO = re.compile(r"^(S-\d{4})\s*[–-]\s*(.+)$")
_ANEXO = re.compile(r"^(Anexo I{1,3})\b")
_TERMO = re.compile(r"^([^:]{3,120}):")
_BLOCO = re.compile(rf"^({'|'.join(BLOCOS)})\s*:", re.IGNORECASE)
# Fica de fora: "1 - Produtor" (lista), "02. Exemplo" (zero à esquerda) e "1.146/70" (número de norma).
_ITEM = re.compile(r"^([1-9]\d?(?:\.\d{1,2})*)(?:\.?\s+(?![–-])(?=\S)|\.(?=[^\W\d]|\()|\.?$)")
# "...conforme o item" no fim da linha: o número que abre a linha seguinte é uma citação.
_REMISSAO = re.compile(r"(\b((sub)?ite(m|ns)|e|ou|a|ao|à|n[oa]s?|d[eoa]s?)|,)$", re.IGNORECASE)
_SUMARIO = re.compile(r"\.{5,}")


@dataclass(frozen=True)
class Linha:
    pagina: int
    texto: str
    negrito: int = 0
    """Quantos caracteres seguidos, desde o começo da linha, estão em negrito. Não conta espaços."""
    tabela: bool = False

    @property
    def toda_em_negrito(self) -> bool:
        return self.negrito >= 0.9 * _letras(self.texto)


@dataclass
class Item:
    """A menor parte do manual que recebe citação."""

    versao: str
    secao: str
    evento: str | None
    bloco: str
    item: str
    titulo: str
    pagina_inicial: int
    pagina_final: int
    texto: str = ""
    tem_tabela: bool = False
    linhas: list[Linha] = field(default_factory=list, repr=False)


def _letras(texto: str) -> int:
    return len(re.sub(r"\s", "", texto))


def numero(item: str) -> list[int]:
    """O item 10.4 vira [10, 4]. Blocos como "Conceito" viram uma lista vazia."""
    return [int(n) for n in item.split(".")] if item[0].isdigit() else []


def vem_depois(novo: list[int], atual: list[int]) -> bool:
    """O próximo item é um filho (1.5 -> 1.5.1) ou o irmão seguinte em algum nível (1.5.6 -> 1.6)."""
    if not atual:
        return set(novo) == {1}
    irmaos = [[*atual[:i], n + 1] for i, n in enumerate(atual)]
    return novo == [*atual, 1] or novo in irmaos


def _paginas_do_sumario(linhas: Iterable[Linha]) -> set[int]:
    return {linha.pagina for linha in linhas if _SUMARIO.search(linha.texto)}


def eventos_do_sumario(linhas: list[Linha]) -> list[str]:
    """Os eventos prometidos pelo sumário. Servem para conferir se a leitura achou todos."""
    paginas = _paginas_do_sumario(linhas)
    achados = [m[1] for x in linhas if x.pagina in paginas and (m := _EVENTO.match(x.texto))]
    return list(dict.fromkeys(achados))


def juntar(linhas: list[Linha]) -> str:
    """Junta as linhas em um texto corrido. Linhas de tabela ficam uma embaixo da outra."""
    texto = ""
    for anterior, atual in zip([None, *linhas], linhas, strict=False):
        if anterior is None:
            texto = atual.texto
        elif atual.tabela or anterior.tabela:
            texto += "\n" + atual.texto
        elif re.search(r"\w-$", anterior.texto):
            texto += atual.texto
        else:
            texto += " " + atual.texto
    return texto


def pagina_do_trecho(item: Item, trecho: str) -> int | None:
    """Em que página do PDF a frase começa. None quando a frase não está no item."""
    procurado = re.sub(r"\s", "", trecho)
    letras, paginas = "", []
    for linha in item.linhas:
        compacta = re.sub(r"\s", "", linha.texto)
        letras += compacta
        paginas += [linha.pagina] * len(compacta)
    posicao = letras.find(procurado) if procurado else -1
    return paginas[posicao] if posicao >= 0 else None


def montar_itens(linhas: list[Linha], versao: str) -> list[Item]:
    sumario = _paginas_do_sumario(linhas)
    inicio = max(sumario) + 1 if sumario else 0
    itens: list[Item] = []
    secao, evento, bloco, titulo = "Capítulo I", None, "", ""

    def abrir(linha: Linha, item: str) -> None:
        itens.append(Item(versao, secao, evento, bloco, item, titulo, linha.pagina, linha.pagina))

    def abre_item(linha: Linha, m: re.Match[str]) -> bool:
        if linha.negrito >= _letras(m[1]):
            return True
        if "." not in m[1] or not itens:
            return False
        anterior = itens[-1].linhas[-1]
        comeca_frase = re.match(r"[(A-ZÀ-Ý]", linha.texto[m.end() :])
        cita_item = not anterior.tabela and _REMISSAO.search(anterior.texto)
        return bool(comeca_frase and not cita_item and vem_depois(numero(m[1]), numero(itens[-1].item)))

    for linha in linhas:
        if linha.pagina < inicio or linha.texto == str(linha.pagina):
            continue
        if not linha.tabela:
            if linha.toda_em_negrito and (m := _CAPITULO.match(linha.texto)):
                secao, evento, bloco, titulo = f"Capítulo {m[1]}", None, "", ""
                abrir(linha, "Abertura")
            elif linha.toda_em_negrito and (m := _EVENTO.match(linha.texto)):
                detalhe = re.search(r"\(.+\)$", m[2])
                secao, evento = f"{m[1]} {detalhe[0]}" if detalhe else m[1], m[1]
                bloco, titulo = "", ""
                abrir(linha, "Abertura")
            elif linha.toda_em_negrito and (m := _ANEXO.match(linha.texto)):
                secao, evento, bloco, titulo = m[1], None, "", ""
                abrir(linha, "Abertura")
            elif secao == GLOSSARIO and (m := _TERMO.match(linha.texto)) and linha.negrito >= _letras(m[1]):
                abrir(linha, m[1])
            elif evento and (m := _BLOCO.match(linha.texto)) and linha.negrito >= _letras(m[1]):
                bloco, titulo = next(b for b in BLOCOS if b.lower() == m[1].lower()), ""
                abrir(linha, bloco)
            elif (m := _ITEM.match(linha.texto)) and abre_item(linha, m):
                if "." not in m[1]:
                    titulo = linha.texto[m.end() :] if linha.toda_em_negrito else ""
                abrir(linha, m[1])
        if not itens:
            abrir(linha, "Abertura")
        itens[-1].linhas.append(linha)

    for item in itens:
        item.texto = juntar(item.linhas)
        item.pagina_final = item.linhas[-1].pagina
        item.tem_tabela = any(x.tabela for x in item.linhas)
    return itens
