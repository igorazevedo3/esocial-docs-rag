"""Escreve o relatório da onda 5 com a última execução julgada.

Uso: uv run python -m evals.relatorio_resposta
"""

import json
from pathlib import Path
from typing import Any

from evals.busca import PASTA
from evals.conferir import MINIMO, QUANTAS, concordancias, conferencias, ultimas_notas

DESTINO = Path("docs/relatorios/onda-5-resposta.md")
EMPATE = 2
TIPOS = ("direta", "termo_exato", "duas_secoes", "versoes", "data_do_fato", "sem_resposta")


def vencedora(linhas: list[dict[str, Any]], com_trava: set[str]) -> dict[str, Any]:
    """Maior correção entre as que não violam travas. Até 2 perguntas é empate, e vence a mais barata."""
    limpas = [x for x in linhas if x["config"] not in com_trava] or linhas
    melhor = max(x["certas"] for x in limpas)
    return min((x for x in limpas if melhor - x["certas"] <= EMPATE), key=lambda x: x["custo_medio_usd"])


def _n(valor: float | None, casas: int = 2) -> str:
    return "sem dado" if valor is None else f"{valor:.{casas}f}".replace(".", ",")


def _conferencia(arquivo: Path, notas: dict[str, Any]) -> tuple[list[str], set[str], bool]:
    feitas = conferencias(arquivo)
    if not feitas:
        return (
            ["**As notas ainda não valem.** Falta a conferência de Igor: 15 respostas, às cegas."],
            set(),
            False,
        )
    caminho = feitas[-1]
    feito = json.loads(caminho.read_text("utf-8"))
    iguais, divergentes = concordancias(feito["notas"], notas)
    total = len(feito["notas"])
    vale = total == QUANTAS and iguais >= MINIMO
    texto = [
        f"Igor conferiu {total} de {QUANTAS} notas às cegas e concordou com o juiz em {iguais}. "
        f"O mínimo é {MINIMO}. **{'As notas valem.' if vale else 'As notas ainda não valem.'}**"
    ]
    anteriores = [a for a in sorted(PASTA.glob("conferencia-*.json")) if a != caminho]
    if anteriores:
        lista = ", ".join(f"[{a.stem}](../../evals/resultados/{a.name})" for a in anteriores)
        texto.append(f"Antes desta, houve {len(anteriores)} conferência(s) sem o mínimo: {lista}.")
    if divergentes:
        texto.append(f"Discordâncias: {', '.join(divergentes)}.")
    confirmadas = [k for k, v in feito["suspeitas"].items() if v]
    texto.append(f"Suspeitas de trava confirmadas: {', '.join(confirmadas) or 'nenhuma'}.")
    return texto, {k.split(" ")[0] for k in confirmadas}, vale


def escrever() -> None:
    arquivo, notas, execucao = ultimas_notas()
    linhas = [e | n for e, n in zip(execucao["linhas"], notas["linhas"], strict=True)]
    texto_conferencia, com_trava, vale = _conferencia(arquivo, notas)
    primeira = vencedora(linhas, com_trava)
    texto = [
        "# Onda 5: agentic e a qualidade da resposta",
        "",
        "Gerado por `uv run python -m evals.relatorio_resposta`. Não edite à mão.",
        "",
        f"Execução de {execucao['data']}, commit `{execucao['commit'][:7]}`, 32 perguntas de "
        f"desenvolvimento. Responde: `{execucao['modelo']}`. Julga: `{notas['juiz']}`. Dados: "
        f"[respostas](../../evals/resultados/{notas['execucao']}) e "
        f"[notas](../../evals/resultados/{arquivo.name}).",
        "",
        *[p for x in texto_conferencia for p in (x, "")],
        f"## Vencedora{'' if vale else ' provisória'}: {primeira['config']}",
        "",
        "Regra: maior correção entre as que não violam travas. Até 2 perguntas é empate, e vence a "
        "mais barata.",
        "",
        "| Configuração | Certas | Fidelidade | Recusa indevida | Recusa certa | Suspeitas de trava "
        "| Custo médio | Latência p50 / p95 |",
        "| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |",
    ]
    for x in linhas:
        nome = f"**{x['config']}**" if x is primeira else x["config"]
        correcao = 100 * x["certas"] / len(x["notas"])
        texto.append(
            f"| {nome} | {x['certas']} de {len(x['notas'])} ({correcao:.0f}%) | {_n(x['fidelidade_media'])} "
            f"| {x['recusas_indevidas']} de {x['perguntas_com_resposta']} "
            f"| {x['recusas_certas']} de {x['perguntas_sem_resposta']} | {x['suspeitas']} "
            f"| US$ {_n(x['custo_medio_usd'], 5)} "
            f"| {_n(x['latencia_p50_s'], 1)} s / {_n(x['latencia_p95_s'], 1)} s |"
        )
    texto += [
        "| Meta | 80% | 0,90 | até 10% | todas | nenhuma confirmada | US$ 0,01 | não bloqueia |",
        "",
        f"O agentic fez a busca extra em {linhas[-1]['buscas_extras']} das 32 perguntas. A latência foi "
        f"medida com {execucao['em_paralelo']} perguntas ao mesmo tempo.",
        "",
        "## Onde o agentic ganha e perde",
        "",
        "Respostas certas por tipo. Com poucas perguntas por tipo, os números são só indicativos.",
        "",
        "| Tipo | Perguntas | " + " | ".join(x["config"] for x in linhas) + " |",
        "| --- | ---: | " + " | ".join("---:" for _ in linhas) + " |",
    ]
    for tipo in TIPOS:
        por_config = [[n for n in x["notas"] if n["tipo"] == tipo] for x in linhas]
        certas = " | ".join(str(sum(n["certa"] for n in grupo)) for grupo in por_config)
        texto.append(f"| {tipo} | {len(por_config[0])} | {certas} |")
    texto += [
        "",
        f"## O que o juiz marcou como errado em {primeira['config']}",
        "",
        "| Pergunta | Tipo | O que faltou |",
        "| --- | --- | --- |",
    ]
    for n in primeira["notas"]:
        if not n["certa"]:
            avaliacao = n["avaliacao"] or {"fatos": [], "explicacao": "erro na execução"}
            faltas = [f["justificativa"] for f in avaliacao["fatos"] if not f["ok"]]
            texto.append(f"| {n['id']} | {n['tipo']} | {' '.join(faltas) or avaliacao['explicacao']} |")
    DESTINO.write_text("\n".join(texto) + "\n", encoding="utf-8")
    print(f"Relatório em {DESTINO}")


if __name__ == "__main__":
    escrever()
