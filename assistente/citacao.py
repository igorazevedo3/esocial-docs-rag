"""Confere se cada citação existe no manual e descobre o item e a página dela.

O modelo aponta o número do trecho e copia uma frase. Seção, item, página e link saem do nosso índice, nunca
do modelo. Assim, ele não tem como inventar uma referência.
"""

from collections.abc import Callable

from pydantic import BaseModel

from assistente.fontes import FONTES
from assistente.itens import Item, pagina_do_trecho
from assistente.trechos import Trecho

MINIMO_DE_PALAVRAS = 4
_IGUAIS = str.maketrans({"“": '"', "”": '"', "‘": "'", "’": "'", "–": "-", "—": "-"})

LerItens = Callable[[str], list[Item]]


class CitacaoInvalida(Exception):
    pass


class Citacao(BaseModel):
    versao: str
    secao: str
    bloco: str
    item: str
    pagina: int
    link: str
    frase: str


def achar(frase: str, texto: str) -> str | None:
    """Devolve a frase como está no texto, ou None quando alguma palavra é diferente.

    Não contam: espaços, maiúsculas, tipo de aspas e de travessão, e a pontuação final. O modelo costuma
    copiar um pedaço da frase, começar com maiúscula e fechar com um ponto que não existe ali.
    """
    posicoes = [i for i, letra in enumerate(texto) if not letra.isspace()]
    compacto = "".join(texto[i] for i in posicoes).translate(_IGUAIS).lower()
    procurada = "".join(frase.split()).translate(_IGUAIS).lower().rstrip(".,;:")
    inicio = compacto.find(procurada) if procurada else -1
    return texto[posicoes[inicio] : posicoes[inicio + len(procurada) - 1] + 1] if inicio >= 0 else None


def conferir(frase: str, trecho: Trecho, itens: list[Item]) -> Citacao:
    if len(frase.split()) < MINIMO_DE_PALAVRAS:
        raise CitacaoInvalida(
            f'A frase "{frase}" é curta demais. Copie pelo menos {MINIMO_DE_PALAVRAS} palavras.'
        )
    literal = achar(frase, trecho.texto)
    if literal is None:
        raise CitacaoInvalida(f'A frase "{frase}" não existe no trecho citado.')
    for origem in trecho.origens:
        for item in itens:
            mesmo = (item.secao, item.bloco, item.item) == (origem.secao, origem.bloco, origem.item)
            if not mesmo or not item.pagina_inicial <= origem.pagina <= item.pagina_final:
                continue
            pagina = pagina_do_trecho(item, literal)
            if pagina is not None:
                return Citacao(
                    versao=trecho.versao,
                    secao=origem.secao,
                    bloco=origem.bloco,
                    item=origem.item,
                    pagina=pagina,
                    link=FONTES[trecho.versao].link(pagina),
                    frase=literal,
                )
    raise CitacaoInvalida(f'A frase "{frase}" passa de um item para outro. Copie uma frase de um item só.')
