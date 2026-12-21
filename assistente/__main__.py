"""Comandos do projeto. Veja a lista com: uv run python -m assistente --help"""

import argparse
import random
import sys

from assistente.fontes import FONTES, PdfDiferente
from assistente.itens import Item
from assistente.leitura import itens_do_manual


def _mostrar(item: Item) -> None:
    paginas = f"p. {item.pagina_inicial}"
    if item.pagina_final != item.pagina_inicial:
        paginas += f" a {item.pagina_final}"
    partes = [f"MOS S-1.3, NO {item.versao}", item.secao, item.bloco, f"item {item.item}", paginas]
    print("\n" + " · ".join(p for p in partes if p))
    print(FONTES[item.versao].link(item.pagina_inicial))
    print(item.texto)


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
        else:
            todos = [i for versao in FONTES for i in itens_do_manual(versao)]
            for item in random.Random(args.semente).sample(todos, args.quantos):
                _mostrar(item)
    except (PdfDiferente, OSError) as erro:
        print(f"Não consegui ler o manual. {erro}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
