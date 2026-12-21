"""Corta o manual em trechos (chunking). O trecho é a unidade que a busca encontra.

Há dois jeitos de cortar, para comparar:
- "tamanho": corta a cada tantas palavras, sem olhar a estrutura. É a linha de base.
- "item": corta onde o item do manual começa e termina, e põe no topo de onde ele veio.
"""

import hashlib
import json
from collections.abc import Callable
from dataclasses import asdict, dataclass
from itertools import groupby, pairwise

from assistente.itens import Item, Linha, juntar, numero

MAXIMO = 300
"""Palavras por trecho."""
SOBREPOSICAO = 50
"""Palavras repetidas entre um trecho e o seguinte. Só no corte por tamanho."""
TITULO_MAXIMO = 25


@dataclass(frozen=True)
class Origem:
    """De onde veio uma parte do trecho. É o que vira citação."""

    secao: str
    evento: str | None
    bloco: str
    item: str
    pagina: int


@dataclass(frozen=True)
class Trecho:
    versao: str
    chunking: str
    cabecalho: str
    texto: str
    origens: tuple[Origem, ...]

    @property
    def id(self) -> str:
        """Depende só do conteúdo. O mesmo trecho tem sempre o mesmo id, e por isso não duplica no banco."""
        return hashlib.sha256(json.dumps(asdict(self), ensure_ascii=False).encode()).hexdigest()[:20]

    @property
    def texto_da_busca(self) -> str:
        return f"{self.cabecalho}\n{self.texto}" if self.cabecalho else self.texto


Marcada = tuple[Item, Linha]


def _palavras(linhas: list[Marcada]) -> int:
    return sum(len(x.texto.split()) for _, x in linhas)


def _trecho(versao: str, chunking: str, cabecalho: str, linhas: list[Marcada]) -> Trecho:
    origens = [
        Origem(item.secao, item.evento, item.bloco, item.item, next(grupo)[1].pagina)
        for item, grupo in ((g[0][0], iter(g)) for g in _por_item(linhas))
    ]
    return Trecho(versao, chunking, cabecalho, juntar([x for _, x in linhas]), tuple(origens))


def _por_item(linhas: list[Marcada]) -> list[list[Marcada]]:
    return [list(grupo) for _, grupo in groupby(linhas, key=lambda par: id(par[0]))]


def por_tamanho(itens: list[Item]) -> list[Trecho]:
    trechos: list[Trecho] = []
    atual: list[Marcada] = []
    novas = 0
    for marcada in [(item, linha) for item in itens for linha in item.linhas]:
        if novas and _palavras([*atual, marcada]) > MAXIMO:
            trechos.append(_trecho(itens[0].versao, "tamanho", "", atual))
            while atual and _palavras(atual) > SOBREPOSICAO:
                atual = atual[1:]
            novas = 0
        atual = [*atual, marcada]
        novas += 1
    if novas:
        trechos.append(_trecho(itens[0].versao, "tamanho", "", atual))
    return trechos


def _so_titulo(item: Item, proximo: Item | None) -> bool:
    """Um título sozinho, como "10. Jornada". Ele vai para o cabeçalho dos itens de dentro dele."""
    if item.tem_tabela or len(item.texto.split()) > TITULO_MAXIMO:
        return False
    if item.item in ("Abertura", "Informações adicionais"):
        return all(x.toda_em_negrito for x in item.linhas)
    tem_filho = proximo is not None and numero(proximo.item) == [*numero(item.item), 1]
    return bool(numero(item.item)) and tem_filho and item.texto[-1] not in ".:;"


def _dividir(linhas: list[Marcada]) -> list[list[Marcada]]:
    """Divide um item longo. Prefere cortar no fim de uma frase, na segunda metade da parte."""
    partes: list[list[Marcada]] = []
    while _palavras(linhas) > MAXIMO:
        cabem = 1
        while _palavras(linhas[: cabem + 1]) <= MAXIMO:
            cabem += 1
        fins = [
            i
            for i in range(1, cabem + 1)
            if (linhas[i - 1][1].tabela or linhas[i - 1][1].texto[-1] in ".;:")
            and _palavras(linhas[:i]) >= MAXIMO / 2
        ]
        corte = fins[-1] if fins else cabem
        partes.append(linhas[:corte])
        linhas = linhas[corte:]
    return [*partes, linhas]


def por_item(itens: list[Item]) -> list[Trecho]:
    trechos: list[Trecho] = []
    secao, titulo_da_secao = "", ""
    titulos: dict[tuple[int, ...], str] = {}
    for item, proximo in pairwise([*itens, None]):
        assert item is not None
        if item.secao != secao:
            secao, titulos = item.secao, {}
            titulo_da_secao = item.linhas[0].texto if item.item == "Abertura" else item.secao
            if item.item == "Abertura" and _so_titulo(item, proximo):
                titulo_da_secao = item.texto
        atual = tuple(numero(item.item))
        if atual:
            titulos = {n: t for n, t in titulos.items() if n == atual[: len(n)] and n != atual}
        if _so_titulo(item, proximo):
            if atual:
                titulos[atual] = item.texto
            continue
        bloco = [item.bloco] if item.bloco else []
        cabecalho = " > ".join([titulo_da_secao, *bloco, *(titulos.values() if atual else [])])
        for i, parte in enumerate(_dividir([(item, linha) for linha in item.linhas])):
            topo = f"{cabecalho} > {item.item} (continuação)" if i else cabecalho
            trechos.append(_trecho(item.versao, "item", topo, parte))
    return trechos


CHUNKINGS: dict[str, Callable[[list[Item]], list[Trecho]]] = {"tamanho": por_tamanho, "item": por_item}
