"""Comandos do projeto. Veja a lista com: uv run python -m assistente --help"""

import argparse
import random
import sys
from typing import Any

import psycopg
from openai import OpenAIError

from assistente import banco, exemplos, publico, servico
from assistente.apresentacao import RESSALVA, onde, passos
from assistente.busca import MODOS, Buscador, IndiceIncompleto, Resultado
from assistente.embeddings import MODELO, FaltaChave, conferir_chave, gerar
from assistente.fontes import FONTES, MAIS_RECENTE, PdfDiferente
from assistente.indexar import indexar
from assistente.itens import Item
from assistente.leitura import itens_do_manual, linhas_do_manual
from assistente.rerank import RERANKERS, FaltaModoCompleto
from assistente.responder import CONFIGS, PADRAO
from assistente.trechos import CHUNKINGS


def _mostrar(item: Item) -> None:
    paginas = f"p. {item.pagina_inicial}"
    if item.pagina_final != item.pagina_inicial:
        paginas += f" a {item.pagina_final}"
    partes = [f"MOS S-1.3, NO {item.versao}", item.secao, item.bloco, f"item {item.item}", paginas]
    print("\n" + " · ".join(p for p in partes if p))
    print(FONTES[item.versao].link(item.pagina_inicial))
    print(item.texto)


def _mostrar_busca(resultados: list[Resultado]) -> None:
    """Uma linha por trecho, com a posição dele em cada etapa. "-" quer dizer que a etapa não o trouxe."""
    print(f"{'final':>5} {'vetorial':>8} {'bm25':>5} {'fusão':>5}  origem")
    for r in resultados:
        origens = ", ".join(f"{o.secao} {o.item} (p. {o.pagina})" for o in r.trecho.origens[:3])
        resto = len(r.trecho.origens) - 3
        print(
            f"{r.posicao:>5} {r.vetorial or '-':>8} {r.bm25 or '-':>5} {r.fusao:>5}  {origens}"
            + (f" e mais {resto}" if resto > 0 else "")
        )
        print(f"{'':27}{r.trecho.texto[:110].replace(chr(10), ' ')}...")


TITULOS = {
    "respondida": "Resposta",
    "nao_encontrada": "Não encontrei a resposta no manual.",
    "versao_nao_coberta": "Versão fora da base.",
}


def _posicoes(busca: dict[str, Any]) -> None:
    print(f"{'final':>5} {'vetorial':>8} {'bm25':>5} {'fusão':>5}  origem")
    for t in busca["trechos"][:5]:
        resto = len(t["origens"]) - 3
        origens = ", ".join(t["origens"][:3]) + (f" e mais {resto}" if resto > 0 else "")
        print(f"{t['final']:>5} {t['vetorial'] or '-':>8} {t['bm25'] or '-':>5} {t['fusao']:>5}  {origens}")


def mostrar_execucao(execucao: dict[str, Any], diagnostico: bool) -> None:
    """Recebe o registro gravado, o mesmo que a API devolve e a página mostra."""
    resposta = execucao["resposta"]
    if resposta:
        print(TITULOS[resposta["situacao"]])
        if resposta["situacao"] == "nao_encontrada" and resposta["afirmacoes"]:
            print("\nO que o manual diz de mais próximo:")
        for afirmacao in resposta["afirmacoes"]:
            print(f"\n- {afirmacao['texto']} " + "".join(f"[{n}]" for n in afirmacao["citacoes"]))
            if afirmacao["ressalva"]:
                print(f"  Atenção: {RESSALVA}. {afirmacao['ressalva']}")
        print(f"\n{resposta['aviso']}")
        for n, c in enumerate(resposta["citacoes"], 1):
            print(f"\n[{n}] MOS S-1.3, consolidado até a NO {c['versao']} · {onde(c)}")
            print(f'    {c["link"]}\n    "{c["frase"]}"')
    if diagnostico:
        print("\n--- Diagnóstico")
        for busca in execucao["buscas"]:
            print(f"Busca na versão {busca['versao']}: {busca['consulta']}")
            _posicoes(busca)
            print(f"Lidos pelo modelo: {len(busca['lidos'])} trechos novos")
        for passo in passos(execucao):
            print(f"- {passo}")
        for i, problemas in enumerate(execucao["problemas"], 1):
            print(f"Tentativa {i}: " + ("citações conferidas" if not problemas else " | ".join(problemas)))
    chamadas = execucao["chamadas"]
    print(
        f"\n{len(chamadas)} chamada(s) ao modelo · {sum(c['entrada'] for c in chamadas)} tokens de entrada "
        f"e {sum(c['saida'] for c in chamadas)} de saída · "
        f"US$ {execucao['custo_usd']:.5f} · {execucao['segundos']:.1f}s"
    )


def main() -> int:
    opcoes = argparse.ArgumentParser(prog="python -m assistente")
    comandos = opcoes.add_subparsers(dest="comando", required=True)
    comandos.add_parser("ler", help="baixa e lê as duas versões do manual")
    mostrar = comandos.add_parser("mostrar", help='exemplo: mostrar 13.2026 S-2206 "1.6"')
    mostrar.add_argument("versao", choices=FONTES)
    mostrar.add_argument("secao", help="S-2206 ou 'Capítulo I'")
    mostrar.add_argument("item", help="1.6 ou 'Prazo de envio'")
    sortear = comandos.add_parser("sortear", help="sorteia itens para conferir contra o PDF")
    sortear.add_argument("quantos", type=int, nargs="?", default=10)
    sortear.add_argument("--semente", type=int, default=1)
    indexacao = comandos.add_parser(
        "indexar", help="corta o manual em trechos e guarda no banco, com os vetores"
    )
    indexacao.add_argument("--modelo", default=MODELO, help="modelo de embedding da OpenAI")
    comandos.add_parser("publicar", help="copia o índice pronto para o banco da página pública")
    buscar = comandos.add_parser("buscar", help='exemplo: buscar "prazo do S-2206"')
    buscar.add_argument("pergunta")
    buscar.add_argument("--versao", choices=FONTES, default=MAIS_RECENTE)
    buscar.add_argument("--chunking", choices=CHUNKINGS, default="item")
    buscar.add_argument("--modo", choices=MODOS, default="hibrida")
    buscar.add_argument("--quantos", type=int, default=5)
    buscar.add_argument(
        "--reranker", choices=RERANKERS, help="relê os 20 primeiros. Precisa do modo completo"
    )
    buscar.add_argument("--modelo", default=MODELO, help="modelo de embedding usado na indexação")
    pergunta = comandos.add_parser("perguntar", help='exemplo: perguntar "Qual é o prazo do S-2299?"')
    pergunta.add_argument("pergunta")
    pergunta.add_argument(
        "--versao", choices=FONTES, help="sem ela, vale a citada na pergunta ou a mais nova"
    )
    pergunta.add_argument("--config", choices=CONFIGS, default=PADRAO)
    pergunta.add_argument("--diagnostico", action="store_true", help="mostra a busca e a conferência")
    exemplo = comandos.add_parser("exemplo", help="mostra uma resposta já gravada, sem chave e sem banco")
    exemplo.add_argument("nome", choices=exemplos.PERGUNTAS)
    exemplo.add_argument("--diagnostico", action="store_true")
    args = opcoes.parse_args()

    try:
        if args.comando == "ler":
            for versao in FONTES:
                itens = itens_do_manual(versao)
                print(f"{versao}: {len(itens)} itens em {len({i.secao for i in itens})} seções")
        elif args.comando == "mostrar":
            achados = [
                i
                for i in itens_do_manual(args.versao)
                if args.secao in (i.secao, i.evento) and i.item == args.item
            ]
            if not achados:
                print("Não encontrei esse item.", file=sys.stderr)
                return 1
            for item in achados:
                _mostrar(item)
        elif args.comando == "indexar":
            with banco.conectar() as conexao:
                conferir_chave()
                indexar(conexao, gerar, args.modelo)
        elif args.comando == "publicar":
            if not (endereco := publico.endereco()):
                print("Falta a DATABASE_URL_PUBLICO. Veja o .env.example.", file=sys.stderr)
                return 1
            with banco.conectar() as origem, banco.conectar(endereco) as destino:
                publico.publicar(origem, destino, {v: linhas_do_manual(v) for v in FONTES})
        elif args.comando == "buscar":
            with banco.conectar() as conexao:
                buscador = Buscador(conexao, args.versao, args.chunking, gerar, args.modelo)
                reordenador = RERANKERS[args.reranker]() if args.reranker else None
                _mostrar_busca(buscador.buscar(args.pergunta, args.modo, args.quantos, reordenador))
        elif args.comando == "perguntar":
            execucao = servico.responder(args.pergunta, args.config, args.versao)
            mostrar_execucao(execucao, args.diagnostico)
            if execucao["erro"]:
                print(execucao["erro"], file=sys.stderr)
                return 1
        elif args.comando == "exemplo":
            mostrar_execucao(exemplos.carregar()[args.nome], args.diagnostico)
        else:
            todos = [i for versao in FONTES for i in itens_do_manual(versao)]
            for item in random.Random(args.semente).sample(todos, args.quantos):
                _mostrar(item)
    except servico.Indisponivel as erro:
        print(erro, file=sys.stderr)
        return 1
    except (PdfDiferente, OSError) as erro:
        print(f"Não consegui ler o manual. {erro}", file=sys.stderr)
        return 1
    except (FaltaChave, IndiceIncompleto, FaltaModoCompleto) as erro:
        print(erro, file=sys.stderr)
        return 1
    except psycopg.OperationalError as erro:
        print(
            f"Não consegui falar com o banco. Ele está ligado? {str(erro).splitlines()[0]}", file=sys.stderr
        )
        return 1
    except OpenAIError as erro:
        print(f"A OpenAI recusou o pedido. {erro}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
