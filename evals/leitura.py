"""Mede a leitura do PDF e escreve o relatório da onda 1.

Uso: uv run python -m evals.leitura
"""

from collections import Counter
from itertools import pairwise
from pathlib import Path
from typing import Any

from assistente.fontes import FONTES
from assistente.itens import Item, eventos_do_sumario, numero, pagina_do_trecho, vem_depois
from assistente.leitura import itens_do_manual, linhas_do_manual
from evals.gabarito import carregar

RELATORIO = Path("docs/relatorios/onda-1-leitura.md")


def eventos_faltando(versao: str) -> set[str]:
    lidos = {i.evento for i in itens_do_manual(versao)}
    return {e for e in eventos_do_sumario(linhas_do_manual(versao)) if e not in lidos}


def quebras_de_numeracao(itens: list[Item]) -> list[tuple[Item, str]]:
    """Itens cujo número não segue o anterior. Pode ser erro de leitura ou do próprio manual."""
    quebras = []
    secao, antes = "", ""
    for item in itens:
        if not (atual := numero(item.item)):
            continue
        if item.secao != secao:
            secao, antes = item.secao, ""
        if not vem_depois(atual, numero(antes) if antes else []):
            quebras.append((item, antes or "início"))
        antes = item.item
    return quebras


def travessias_de_pagina(itens: list[Item]) -> tuple[int, int]:
    """Quantas vezes um item passa de uma página para outra, e em quantas o número da página ficou no meio."""
    pares = [(a, b) for i in itens for a, b in pairwise(i.linhas) if a.pagina != b.pagina]
    return len(pares), sum(a.texto == str(a.pagina) or b.texto == str(b.pagina) for a, b in pares)


def conferir_fonte(fonte: dict[str, Any], itens: list[Item]) -> str | None:
    """Diz o que está errado na fonte do gabarito, ou None quando ela bate com a leitura."""
    candidatos = [i for i in itens if fonte["secao"] in (i.secao, i.evento) and i.item == fonte["item"]]
    if not candidatos:
        return "item não encontrado"
    paginas = [p for i in candidatos if (p := pagina_do_trecho(i, fonte["trecho"])) is not None]
    if not paginas:
        return "frase fora do item"
    if fonte["pagina"] not in paginas:
        return f"página {paginas[0]}, e não {fonte['pagina']}"
    return None


def conferir_gabarito() -> tuple[int, list[str]]:
    lidos = {versao: itens_do_manual(versao) for versao in FONTES}
    total, erros = 0, []
    for caso in carregar():
        for fonte in caso.get("fontes", []):
            total += 1
            if erro := conferir_fonte(fonte, lidos[fonte["versao"]]):
                erros.append(f"{caso['id']}, {fonte['versao']} {fonte['secao']} {fonte['item']}: {erro}")
    return total, erros


def escrever_relatorio() -> str:
    texto = [
        "# Onda 1: leitura do PDF",
        "",
        "Gerado por `uv run python -m evals.leitura`. Não edite à mão.",
        "",
        "| Versão | Páginas lidas | Seções | Itens | Eventos no sumário | Não encontrados |",
        "| --- | ---: | ---: | ---: | ---: | ---: |",
    ]
    for versao in FONTES:
        itens, linhas = itens_do_manual(versao), linhas_do_manual(versao)
        texto.append(
            f"| {versao} | {len({x.pagina for x in linhas})} | {len({i.secao for i in itens})} "
            f"| {len(itens)} | {len(eventos_do_sumario(linhas))} | {len(eventos_faltando(versao))} |"
        )
    total, erros = conferir_gabarito()
    texto += ["", "## Gabarito de desenvolvimento", ""]
    texto += [f"{total - len(erros)} de {total} frases estão no item e na página indicados."]
    texto += [f"- {e}" for e in erros]
    texto += ["", "## Itens que atravessam páginas", ""]
    for versao in FONTES:
        vezes, sujas = travessias_de_pagina(itens_do_manual(versao))
        texto.append(
            f"- {versao}: {vezes} mudanças de página dentro de um item, {sujas} com o número no meio."
        )
    texto += [
        "",
        "## Quebras de numeração",
        "",
        "Itens cujo número não segue o anterior. As que restaram estão assim no próprio manual.",
        "",
    ]
    texto += ["| Versão | Seção | Depois de | Veio | Página |", "| --- | --- | --- | --- | ---: |"]
    for versao in FONTES:
        for item, antes in quebras_de_numeracao(itens_do_manual(versao)):
            texto.append(f"| {versao} | {item.secao} | {antes} | {item.item} | {item.pagina_inicial} |")
    texto += [
        "",
        "## Tabelas",
        "",
        "Cada linha da tabela vira uma linha de texto, com as células separadas por `|`, dentro do item em "
        "que a tabela aparece. Quadros de uma coluna só entram como texto comum. Células mescladas e "
        "cabeçalhos em mais de uma linha podem sair desalinhados.",
        "",
        "| Versão | Itens com tabela | Páginas com tabela |",
        "| --- | ---: | --- |",
    ]
    for versao in FONTES:
        com_tabela = sum(i.tem_tabela for i in itens_do_manual(versao))
        paginas = Counter(x.pagina for x in linhas_do_manual(versao) if x.tabela)
        texto.append(f"| {versao} | {com_tabela} | {', '.join(map(str, sorted(paginas)))} |")
    return "\n".join(texto) + "\n"


if __name__ == "__main__":
    RELATORIO.parent.mkdir(parents=True, exist_ok=True)
    RELATORIO.write_text(escrever_relatorio(), encoding="utf-8")
    print(RELATORIO.read_text("utf-8"))
