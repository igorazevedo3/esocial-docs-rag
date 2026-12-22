"""Põe o manual no banco. Pode rodar de novo à vontade: só gera os vetores que faltam."""

from concurrent.futures import ThreadPoolExecutor
from itertools import repeat

from assistente import banco
from assistente.embeddings import MODELO, Gerador
from assistente.fontes import FONTES
from assistente.itens import Item
from assistente.leitura import itens_do_manual
from assistente.trechos import CHUNKINGS

LOTE = 100


def indexar_itens(conexao: banco.Conexao, itens: list[Item], gerar: Gerador, modelo: str = MODELO) -> None:
    versao = itens[0].versao
    for chunking, cortar in CHUNKINGS.items():
        trechos = cortar(itens)
        banco.guardar_trechos(conexao, trechos)
        textos = {t.id: t.texto_da_busca for t in trechos}
        faltam = banco.sem_vetor(conexao, versao, chunking, modelo)
        lotes = [faltam[i : i + LOTE] for i in range(0, len(faltam), LOTE)]
        # Cada lote é gravado quando fica pronto. Se a internet cair, a próxima execução continua daí.
        with ThreadPoolExecutor(4) as executor:
            prontos = executor.map(gerar, [[textos[i] for i in ids] for ids in lotes], repeat(modelo))
            for ids, vetores in zip(lotes, prontos, strict=True):
                banco.guardar_vetores(conexao, modelo, dict(zip(ids, vetores, strict=True)))
        print(f"{versao}, corte por {chunking}: {len(trechos)} trechos, {len(faltam)} vetores novos")


def indexar(conexao: banco.Conexao, gerar: Gerador, modelo: str = MODELO) -> None:
    for versao in FONTES:
        indexar_itens(conexao, itens_do_manual(versao), gerar, modelo)
