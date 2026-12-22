"""Transforma o registro de uma execução em textos para a tela. Não calcula nada novo sobre a resposta."""

from dataclasses import dataclass
from typing import Any

RESSALVA = "Confira no manual antes de agir: pode faltar uma condição"
NA_TABELA = 10


@dataclass(frozen=True)
class Linha:
    origem: str
    vetorial: str
    bm25: str
    fusao: str
    modelo: str
    """citado, leu, já lido ou não leu."""


@dataclass(frozen=True)
class Quadro:
    nome: str
    consulta: str
    linhas: list[Linha]


def onde(citacao: dict[str, Any]) -> str:
    item = "" if citacao["item"] == citacao["bloco"] else f"item {citacao['item']}"
    partes = (citacao["secao"], citacao["bloco"], item, f"p. {citacao['pagina']}")
    return " · ".join(p for p in partes if p)


def _posicao(valor: int | None) -> str:
    return f"{valor}º" if valor else "–"


def quadros(execucao: dict[str, Any]) -> list[Quadro]:
    """Um quadro por busca, com a posição de cada trecho em cada etapa."""
    buscas, resposta = execucao["buscas"], execucao["resposta"]
    citados = (
        [(c["versao"], f"{c['secao']} {c['item']} (p. ") for c in resposta["citacoes"]] if resposta else []
    )
    lidos = {id_ for b in buscas for id_ in b["lidos"]}
    varias = len({b["versao"] for b in buscas}) > 1
    vistas: dict[str, int] = {}
    saida = []
    for b in buscas:
        vistas[b["versao"]] = vistas.get(b["versao"], 0) + 1
        # A busca extra pode ser a primeira em outra versão. O que a identifica é a consulta.
        vez = 1 if b["consulta"] == execucao["pergunta"] and vistas[b["versao"]] == 1 else 2
        linhas = []
        for t in b["trechos"][:NA_TABELA]:
            usado = any(
                v == b["versao"] and o.startswith(inicio) for v, inicio in citados for o in t["origens"]
            )
            if t["id"] not in lidos:
                modelo = "não leu"
            elif usado:
                modelo = "citado"
            else:
                modelo = "leu" if t["id"] in b["lidos"] else "já lido"
            resto = len(t["origens"]) - 1
            origem = t["origens"][0] + (f" e mais {resto}" if resto else "")
            linhas.append(
                Linha(origem, _posicao(t["vetorial"]), _posicao(t["bm25"]), _posicao(t["fusao"]), modelo)
            )
        nome = f"{vez}ª busca" + (f" · {b['versao']}" if varias else "")
        saida.append(Quadro(nome, b["consulta"], linhas))
    return saida


def posicao_do_citado(execucao: dict[str, Any]) -> str:
    """O resumo do diagnóstico: em que lugar a busca pôs o primeiro trecho citado."""
    partes = []
    for quadro in quadros(execucao):
        achado = next((x.fusao for x in quadro.linhas if x.modelo == "citado"), None)
        partes.append(f"{quadro.nome}, {achado or f'fora dos {NA_TABELA} primeiros'}")
    return "; ".join(partes)


def passos(execucao: dict[str, Any]) -> list[str]:
    """O que o assistente fez, na ordem."""
    primeiras = [b["versao"] for b in execucao["buscas"] if b["consulta"] == execucao["pergunta"]]
    if not primeiras:
        return []
    saida = [f"Buscou na versão {' e na '.join(dict.fromkeys(primeiras))}."]
    decisao = execucao["decisao"]
    if decisao and decisao["basta"]:
        saida.append("Decidiu que os trechos bastavam.")
    elif decisao:
        saida.append(f"Decidiu buscar mais uma vez. {decisao['falta']}")
    if len(execucao["problemas"]) == 1:
        saida.append("Escreveu a resposta e conferiu as citações.")
    elif execucao["problemas"]:
        saida.append("Escreveu a resposta, conferiu as citações e corrigiu uma vez.")
    resposta = execucao["resposta"]
    if resposta and any(a["ressalva"] for a in resposta["afirmacoes"]):
        saida.append("A conferência ainda deixou uma ressalva, mostrada na resposta.")
    return saida


def medidas(execucao: dict[str, Any]) -> str:
    custo = f"{execucao['custo_usd']:.5f}".replace(".", ",")
    segundos = f"{execucao['segundos']:.1f}".replace(".", ",")
    ano, mes, dia = execucao["data"][:10].split("-")
    return f"US$ {custo} · {segundos} s · {len(execucao['chamadas'])} chamadas ao modelo · {dia}/{mes}/{ano}"
