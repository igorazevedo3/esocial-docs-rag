"""Escreve o relatório da onda 3 a partir dos arquivos de resultado. Não mede nada.

Uso: uv run python -m evals.relatorio_busca
"""

import json
from pathlib import Path
from typing import Any

from evals.busca import escolher_embedding, ultimo

RELATORIO = Path("docs/relatorios/onda-3-busca.md")
METAS = {"recall@5": 0.85, "mrr": 0.70}


def _n(valor: float, casas: int = 2) -> str:
    return f"{valor:.{casas}f}".replace(".", ",")


def _seg(valor: float) -> str:
    return f"{_n(valor)} s"


def melhor(linhas: list[dict[str, Any]]) -> dict[str, Any]:
    """Regra escrita em docs/decisoes.md antes da matriz."""
    topo = max(linha["fontes_entre_5"] for linha in linhas)
    empatadas = [linha for linha in linhas if topo - linha["fontes_entre_5"] <= 2]
    return min(empatadas, key=lambda linha: linha["latencia_p50_s"])


def nome(linha: dict[str, Any]) -> str:
    """O BM25 não usa embedding, então o modelo não aparece no nome dele."""
    c = linha["config"]
    modelo = None if c["modo"] == "bm25" else c["modelo"].removeprefix("text-embedding-")
    return " · ".join(p for p in (c["chunking"], c["modo"], c["reranker"], modelo) if p)


def _ressalvas(linhas: list[dict[str, Any]], vencedora: dict[str, Any]) -> list[str]:
    """Diz quando a vitória foi apertada, para o leitor não tomar empate por diferença."""
    topo = max(linhas, key=lambda linha: (linha["fontes_entre_5"], -linha["latencia_p50_s"]))
    texto = []
    if topo is not vencedora:
        texto.append(
            f"- A que mais acertou foi {nome(topo)}, com {topo['fontes_entre_5']} fontes contra "
            f"{vencedora['fontes_entre_5']}, e latência mediana de {_seg(topo['latencia_p50_s'])}."
        )
    empatadas = sorted(
        (
            linha
            for linha in linhas
            if linha is not vencedora and linha["fontes_entre_5"] == vencedora["fontes_entre_5"]
        ),
        key=lambda linha: linha["latencia_p50_s"],
    )
    for outra in empatadas[:1]:
        diferenca = (outra["latencia_p50_s"] - vencedora["latencia_p50_s"]) * 1000
        if diferenca < 10:
            texto.append(
                f"- {nome(outra)} teve as mesmas {outra['fontes_entre_5']} fontes e perdeu o desempate por "
                f"{_n(diferenca, 1)} ms, o que é ruído de medição. Na prática, as duas empatam."
            )
    return texto


def _tabela(linhas: list[dict[str, Any]], destaque: str | None = None) -> list[str]:
    texto = [
        "| Configuração | Fontes no top 5 | recall@5 | recall@20 | MRR | recall em 2.000 tokens "
        "| Perdidas: leitura / busca / ordenação | Latência p50 / p95 | Custo por pergunta |",
        "| --- | ---: | ---: | ---: | ---: | ---: | :---: | ---: | ---: |",
    ]
    for linha in linhas:
        rotulo = f"**{nome(linha)}**" if nome(linha) == destaque else nome(linha)
        perdidas = " / ".join(str(v) for v in linha["perdidas"].values())
        texto.append(
            f"| {rotulo} | {linha['fontes_entre_5']} de {linha['fontes']} | {_n(linha['recall@5'])} "
            f"| {_n(linha['recall@20'])} | {_n(linha['mrr'])} | {_n(linha['recall@2000_tokens'])} "
            f"| {perdidas} "
            f"| {_seg(linha['latencia_p50_s'])} / {_seg(linha['latencia_p95_s'])} "
            f"| US$ {linha['custo_medio_usd']:.7f} |"
        )
    return texto


def _cabecalho(dados: dict[str, Any], arquivo: Path) -> str:
    aviso = (
        " Havia arquivos sem commit no fim da execução. Veja as [decisões](../decisoes.md)."
        if dados.get("codigo_sem_commit")
        else ""
    )
    return (
        f"Execução de {dados['data'][:16].replace('T', ' ')} UTC, commit `{dados['commit'][:7]}`, "
        f"{dados['perguntas']} perguntas, máquina com {dados['maquina']['cpus']} núcleos. "
        f"Dados: [`{arquivo.name}`](../../{arquivo.as_posix()}).{aviso}"
    )


def escrever() -> str:
    arquivo_emb, arquivo_mat = ultimo("embeddings"), ultimo("matriz")
    emb, mat = (json.loads(a.read_text("utf-8")) for a in (arquivo_emb, arquivo_mat))
    vencedora = melhor(mat["linhas"])
    texto = [
        "# Onda 3: medir a busca",
        "",
        "Gerado por `uv run python -m evals.relatorio_busca` a partir dos resultados. Não edite à mão.",
        "",
        "Como ler: **recall@5** é a parte das fontes da pergunta que aparece entre os 5 primeiros "
        "trechos. **MRR** fica perto de 1 quando a primeira fonte certa vem em 1º lugar. **Recall "
        "em 2.000 tokens** usa o mesmo volume de texto em todos os cortes, para o corte com trechos"
        " maiores não levar vantagem. Uma fonte **perdida** está fora dos 5 primeiros, com a etapa "
        "culpada. A latência é o tempo de espera de quem pergunta, e o custo é o do embedding da "
        "pergunta. Os rerankers rodam na CPU, sem custo de API.",
        "",
        f"## Melhor busca: {nome(vencedora)}",
        "",
        f"- recall@5 {_n(vencedora['recall@5'])} (meta {_n(METAS['recall@5'])}) e "
        f"MRR {_n(vencedora['mrr'])} (meta {_n(METAS['mrr'])}).",
        "- Regra: mais fontes entre as 5 primeiras. Até 2 fontes de diferença é empate, e vence a mais "
        "rápida.",
        *_ressalvas(mat["linhas"], vencedora),
        "",
        "## Matriz",
        "",
        _cabecalho(mat, arquivo_mat),
        "",
        *_tabela(mat["linhas"], nome(vencedora)),
        "",
        "## Escolha do embedding",
        "",
        _cabecalho(emb, arquivo_emb),
        "",
        *_tabela(emb["linhas"]),
        "",
        f"Escolhido: `{escolher_embedding(arquivo_emb)}`. A regra soma as fontes da busca vetorial nos dois "
        "cortes. O `3-large` só vence se passar por mais de 2 fontes.",
        "",
        f"## Fontes perdidas na melhor busca ({nome(vencedora)})",
        "",
        "| Pergunta | Tipo | Fonte | Posição | Etapa culpada |",
        "| --- | --- | --- | ---: | --- |",
    ]
    for pergunta in vencedora["perguntas"]:
        for fonte in pergunta["fontes"]:
            if fonte["culpada"]:
                texto.append(
                    f"| {pergunta['id']} | {pergunta['tipo']} "
                    f"| {fonte['versao']} {fonte['secao']} {fonte['item']} "
                    f"| {fonte['posicao'] or 'fora'} | {fonte['culpada']} |"
                )
    tipos = sorted({p["tipo"] for p in vencedora["perguntas"]})
    texto += [
        "",
        "## Por tipo de pergunta, na melhor busca",
        "",
        "Com poucas perguntas por tipo, estes números são só indicativos.",
        "",
        "| Tipo | Perguntas | recall@5 | MRR |",
        "| --- | ---: | ---: | ---: |",
    ]
    for tipo in tipos:
        do_tipo = [p for p in vencedora["perguntas"] if p["tipo"] == tipo]
        r5 = sum(p["recall@5"] for p in do_tipo) / len(do_tipo)
        mrr = sum(p["rr"] for p in do_tipo) / len(do_tipo)
        texto.append(f"| {tipo} | {len(do_tipo)} | {_n(r5)} | {_n(mrr)} |")
    preparo = {
        nome(linha): sum(p["preparo_s"] for p in linha["perguntas"])
        for linha in mat["linhas"]
        if linha["config"]["reranker"] == "mlateon"
    }
    if preparo:
        texto += [
            "",
            "## Preparo do mLateOn",
            "",
            "Tempo para calcular os vetores dos trechos candidatos, feito uma vez e guardado em disco. "
            "Não entra na latência.",
            "",
            *[f"- {rotulo}: {_n(s / 60, 1)} min" for rotulo, s in preparo.items()],
        ]
    return "\n".join(texto) + "\n"


if __name__ == "__main__":
    RELATORIO.parent.mkdir(parents=True, exist_ok=True)
    RELATORIO.write_text(escrever(), encoding="utf-8")
    print(RELATORIO.read_text("utf-8"))
