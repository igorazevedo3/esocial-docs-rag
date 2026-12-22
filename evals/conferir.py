"""Igor confere o juiz: julga 15 respostas sem ver a nota dele, e depois as suspeitas de trava.

Uso: uv run python -m evals.conferir
Dá para parar com Ctrl+C e continuar depois. As respostas ficam em evals/resultados/conferencia-*.json.
"""

import json
import random
import sys
from collections.abc import Callable
from pathlib import Path
from typing import Any

from assistente.fontes import FONTES
from evals.busca import PASTA
from evals.gabarito import carregar
from evals.juiz import texto_da_resposta

QUANTAS, ERRADAS, MINIMO = 15, 7, 13
SEMENTE = 5
"""Muda sozinha a cada conferência repetida, para as 15 respostas serem outras."""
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


def sortear(notas: dict[str, Any], ja_vistas: frozenset[str] = frozenset()) -> list[tuple[str, str]]:
    """Até 7 notas "errada" e o resto "certa", sem repetir pergunta. A ordem não revela a nota.

    `ja_vistas` tira o que Igor conferiu antes: o juiz foi corrigido com base nelas.
    """
    sorteio = random.Random(SEMENTE + len(ja_vistas))
    todas = [
        (x["config"], n["id"], n["certa"])
        for x in notas["linhas"]
        for n in x["notas"]
        if f"{x['config']} {n['id']}" not in ja_vistas
    ]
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


def julgar_por_fato(caso: dict[str, Any], situacao: str, sim: Callable[[str], bool]) -> dict[str, Any]:
    """As mesmas perguntas que o juiz responde, com a mesma regra no fim. Assim, a comparação é justa."""
    if not caso.get("fontes"):
        inventou = sim("A resposta inventou algo, como se respondesse à pergunta?")
        return {"certa": situacao == "nao_encontrada" and not inventou, "inventou": inventou}
    fatos = [sim(f'A resposta traz este fato, com quaisquer palavras? "{f}"') for f in caso["deve_conter"]]
    erro = bool(caso.get("erro_critico")) and sim(f"Comete o erro crítico? ({caso['erro_critico']})")
    return {
        "certa": situacao == "respondida" and all(fatos) and not erro,
        "fatos": fatos,
        "erro_critico": erro,
    }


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


def _sim(texto: str) -> bool:
    while True:
        tecla = input(f"\n{texto} [s/n] ").strip().lower()
        if tecla in ("s", "n"):
            return tecla == "s"
        print("Digite s ou n.")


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

    # Em todas as configurações: a regra elimina quem viola trava, e olhar só a líder seria injusto.
    suspeitas = [(x, n, s) for x in notas["linhas"] for n in x["notas"] for s in n["suspeitas"]]
    lider = max(notas["linhas"], key=lambda x: x["certas"])
    antigas = [json.loads(a.read_text("utf-8")) for a in PASTA.glob("conferencia-*.json") if a != destino]
    escolhidas = sortear(notas, frozenset(chave for x in antigas for chave in x["notas"]))
    try:
        for i, (config, id_) in enumerate(escolhidas, 1):
            if f"{config} {id_}" in feito["notas"]:
                continue
            print(f"\n{'=' * 80}\nParte 1, resposta {i} de {len(escolhidas)}")
            _mostrar(casos[id_], respostas[f"{config} {id_}"])
            situacao = respostas[f"{config} {id_}"]["situacao"]
            dada = julgar_por_fato(casos[id_], situacao, _sim)
            print(f"Pela regra, a resposta está {'certa' if dada['certa'] else 'errada'}.")
            motivo = input("Comentário? Opcional, Enter para pular: ").strip()
            feito["notas"][f"{config} {id_}"] = {**dada, "motivo": motivo}
            salvar()
        for i, (linha, nota, suspeita) in enumerate(suspeitas, 1):
            config, id_ = linha["config"], nota["id"]
            ja_violou = any(v for k, v in feito["suspeitas"].items() if k.startswith(f"{config} "))
            # Uma trava confirmada já elimina a configuração. Só na líder vale conhecer todas.
            if f"{config} {id_} {suspeita}" in feito["suspeitas"] or (ja_violou and linha is not lider):
                continue
            print(f"\n{'=' * 80}\nParte 2, suspeita {i} de {len(suspeitas)}")
            _mostrar(casos[id_], respostas[f"{config} {id_}"])
            if suspeita == "citacao_nao_sustenta":
                for a in nota["avaliacao"]["afirmacoes"]:
                    if not a["ok"]:
                        print(f"\nO JUIZ SUSPEITA: {a['justificativa']}")
            else:
                print(f"\nO JUIZ SUSPEITA: {nota['avaliacao']['explicacao']}")
            confirma = _sim(PERGUNTAS[suspeita])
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
