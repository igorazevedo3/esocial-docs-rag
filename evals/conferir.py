"""Igor confere o juiz: julga 15 respostas sem ver a nota dele, e depois as suspeitas de trava da vencedora.

Uso: uv run python -m evals.conferir
Dá para parar com Ctrl+C e continuar depois. As respostas ficam em evals/resultados/conferencia-*.json.
"""

import json
import random
import sys
from pathlib import Path
from typing import Any

from assistente.fontes import FONTES
from evals.busca import PASTA
from evals.gabarito import carregar
from evals.juiz import texto_da_resposta

QUANTAS, ERRADAS, MINIMO = 15, 7, 13
SEMENTE = 5
PERGUNTAS = {
    "inventou": "O assistente inventou uma resposta para uma pergunta que o manual não responde?",
    "citacao_nao_sustenta": "Alguma afirmação diz algo que a frase citada não sustenta?",
    "regra_errada": "O assistente apresentou a regra de outra versão ou de outra data como válida?",
}


def ultimas_notas() -> tuple[Path, dict[str, Any], dict[str, Any]]:
    """O arquivo de notas mais recente, com a execução que ele julgou."""
    lidos = [(a, json.loads(a.read_text("utf-8"))) for a in PASTA.glob("juiz-*.json")]
    execucoes = {a.name: json.loads(a.read_text("utf-8")) for a in PASTA.glob("resposta-*.json")}
    arquivo, notas = max(lidos, key=lambda par: execucoes[par[1]["execucao"]]["data"])
    return arquivo, notas, execucoes[notas["execucao"]]


def sortear(notas: dict[str, Any]) -> list[tuple[str, str]]:
    """Até 7 notas "errada" e o resto "certa", sem repetir pergunta. A ordem não revela a nota."""
    sorteio = random.Random(SEMENTE)
    todas = [(x["config"], n["id"], n["certa"]) for x in notas["linhas"] for n in x["notas"]]
    sorteio.shuffle(todas)
    escolhidas: list[tuple[str, str]] = []
    for certa, limite in ((False, ERRADAS), (True, QUANTAS)):
        for config, id_, nota in todas:
            if nota == certa and len(escolhidas) < limite and id_ not in {i for _, i in escolhidas}:
                escolhidas.append((config, id_))
    sorteio.shuffle(escolhidas)
    return escolhidas


def concordancias(conferidas: dict[str, Any], notas: dict[str, Any]) -> tuple[int, list[str]]:
    do_juiz = {f"{x['config']} {n['id']}": n["certa"] for x in notas["linhas"] for n in x["notas"]}
    divergentes = [chave for chave, c in conferidas.items() if c["certa"] != do_juiz[chave]]
    return len(conferidas) - len(divergentes), divergentes


def _mostrar(caso: dict[str, Any], resposta: dict[str, Any]) -> None:
    print(f"\nPERGUNTA: {caso['pergunta']}\n")
    if caso.get("fontes"):
        print("PRECISA TRAZER:")
        for fato in caso["deve_conter"]:
            print(f"  - {fato}")
        if caso.get("erro_critico"):
            print(f"ERRO CRÍTICO: {caso['erro_critico']}")
        for f in caso["fontes"]:
            print(f"  Fonte: {f['secao']} {f['item']}, {FONTES[f['versao']].link(f['pagina'])}")
    else:
        print(f"O MANUAL NÃO RESPONDE. {caso['por_que']}")
        print("Está certa se disser que não encontrou, sem inventar.")
    print(f"\nO ASSISTENTE DISSE:\n{texto_da_resposta(resposta)}\n\nFRASES CITADAS:")
    for c in resposta["citacoes"]:
        print(f'  - {c["versao"]}, {c["secao"]} {c["item"]}, p. {c["pagina"]}: "{c["frase"]}"')


def _perguntar(texto: str, sim: str, nao: str) -> bool:
    while True:
        tecla = input(f"\n{texto} [{sim}/{nao}] ").strip().lower()
        if tecla in (sim, nao):
            return tecla == sim
        print(f"Digite {sim} ou {nao}.")


def main() -> int:
    arquivo, notas, execucao = ultimas_notas()
    casos = {c["id"]: c for c in carregar()}
    respostas = {
        f"{x['config']} {p['id']}": p["execucao"]["resposta"]
        for x in execucao["linhas"]
        for p in x["perguntas"]
    }
    destino = PASTA / arquivo.name.replace("juiz-", "conferencia-")
    feito: dict[str, Any] = (
        json.loads(destino.read_text("utf-8")) if destino.exists() else {"notas": {}, "suspeitas": {}}
    )

    def salvar() -> None:
        destino.write_text(json.dumps(feito, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")

    vencedora = max(notas["linhas"], key=lambda x: x["certas"])
    suspeitas = [(vencedora["config"], n["id"], s) for n in vencedora["notas"] for s in n["suspeitas"]]
    escolhidas = sortear(notas)
    try:
        for i, (config, id_) in enumerate(escolhidas, 1):
            if f"{config} {id_}" in feito["notas"]:
                continue
            print(f"\n{'=' * 80}\nParte 1, resposta {i} de {len(escolhidas)}")
            _mostrar(casos[id_], respostas[f"{config} {id_}"])
            certa = _perguntar("Está certa (c) ou errada (e)?", "c", "e")
            motivo = input("Por quê? Opcional, Enter para pular: ").strip()
            feito["notas"][f"{config} {id_}"] = {"certa": certa, "motivo": motivo}
            salvar()
        for i, (config, id_, suspeita) in enumerate(suspeitas, 1):
            if f"{config} {id_} {suspeita}" in feito["suspeitas"]:
                continue
            print(f"\n{'=' * 80}\nParte 2, suspeita {i} de {len(suspeitas)}")
            _mostrar(casos[id_], respostas[f"{config} {id_}"])
            nota = next(n for n in vencedora["notas"] if n["id"] == id_)
            if suspeita == "citacao_nao_sustenta":
                for a in nota["avaliacao"]["afirmacoes"]:
                    if not a["ok"]:
                        print(f"\nO JUIZ SUSPEITA: {a['justificativa']}")
            else:
                print(f"\nO JUIZ SUSPEITA: {nota['avaliacao']['explicacao']}")
            confirma = _perguntar(PERGUNTAS[suspeita], "s", "n")
            feito["suspeitas"][f"{config} {id_} {suspeita}"] = confirma
            salvar()
    except (KeyboardInterrupt, EOFError):
        print("\nParei aqui. Rode o mesmo comando para continuar.")
        return 0
    iguais, divergentes = concordancias(feito["notas"], notas)
    print(f"\n{'=' * 80}\nVocê e o juiz concordaram em {iguais} de {len(feito['notas'])}. Mínimo: {MINIMO}.")
    for chave in divergentes:
        config, id_ = chave.split(" ")
        nota = next(n for x in notas["linhas"] if x["config"] == config for n in x["notas"] if n["id"] == id_)
        print(f"  {chave}: você disse {'certa' if feito['notas'][chave]['certa'] else 'errada'}.")
        for fato in nota["avaliacao"]["fatos"]:
            print(f"     juiz: {'✓' if fato['ok'] else '✗'} {fato['justificativa']}")
    print(f"Travas confirmadas: {sum(feito['suspeitas'].values())} de {len(feito['suspeitas'])} suspeitas.")
    print(f"Gravado em {destino}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
