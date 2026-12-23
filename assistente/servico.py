"""O único caminho entre uma pergunta e a resposta. O terminal, a API e a página passam por aqui."""

import logging
from collections.abc import Callable
from functools import cache
from typing import Any

import psycopg

from assistente import banco, publico, rastro
from assistente.busca import Buscador, IndiceIncompleto
from assistente.embeddings import FaltaChave, conferir_chave, gerar
from assistente.fontes import PdfDiferente
from assistente.itens import Item
from assistente.leitura import itens_do_manual
from assistente.responder import CANCELADA, PADRAO, Assistente
from assistente.trechos import Trecho

_itens = cache(itens_do_manual)
_trechos_publicos: dict[tuple[str, str], dict[str, Trecho]] = {}
_itens_publicos: dict[str, list[Item]] = {}
FORA_DO_AR = "A pergunta ao vivo está fora do ar agora. Esta tentativa não contou no seu limite."


class Indisponivel(Exception):
    """Falta algo para responder. A mensagem diz o que é e pode ir direto para a tela."""


def responder(
    pergunta: str,
    config: str = PADRAO,
    versao: str | None = None,
    avisar: Callable[[str], None] = lambda etapa: None,
    visitante: str = "",
) -> dict[str, Any]:
    """Responde, grava em `dados/execucoes.jsonl` e devolve o mesmo registro que gravou.

    Na página pública, conta a pergunta no limite do visitante e não grava nada do que ele escreveu.
    """
    if endereco := publico.endereco():
        return _responder_em_publico(endereco, pergunta, config, versao, avisar, visitante)
    try:
        conferir_chave()
        with banco.conectar() as conexao:
            assistente = Assistente(lambda v, c: Buscador(conexao, v, c, gerar), _itens)
            execucao = assistente.perguntar(pergunta, config, versao, avisar).para_gravar()
        rastro.gravar(execucao)
    except (FaltaChave, IndiceIncompleto) as erro:
        raise Indisponivel(str(erro)) from erro
    except psycopg.OperationalError as erro:
        motivo = (str(erro).splitlines() or [""])[0]
        raise Indisponivel(f"Não consegui falar com o banco. Ele está ligado? {motivo}") from erro
    except (PdfDiferente, OSError) as erro:
        raise Indisponivel(f"Não consegui ler o manual. {erro}") from erro
    rastro.enviar()
    return execucao


def _responder_em_publico(
    endereco: str,
    pergunta: str,
    config: str,
    versao: str | None,
    avisar: Callable[[str], None],
    visitante: str,
) -> dict[str, Any]:
    """Como `responder`, com limite. O motivo de uma falha vai para o log, e não para a tela."""
    try:
        conferir_chave()
        with banco.conectar(endereco) as conexao:

            def buscador(v: str, corte: str) -> Buscador:
                # O índice público só muda com o comando publicar. Guardar poupa o tráfego do plano gratuito.
                novo = Buscador(conexao, v, corte, gerar, trechos=_trechos_publicos.get((v, corte)))
                _trechos_publicos[v, corte] = novo.trechos()
                return novo

            def itens(v: str) -> list[Item]:
                if v not in _itens_publicos:
                    _itens_publicos[v] = publico.ler_itens(conexao, v)
                return _itens_publicos[v]

            reserva, restam = publico.reservar(conexao, visitante)
            falhou = True
            try:
                execucao = Assistente(buscador, itens).perguntar(pergunta, config, versao, avisar)
                falhou = execucao.erro not in (None, "", CANCELADA)
            finally:
                if falhou:
                    publico.devolver(conexao, reserva)
    except publico.LimiteAtingido as erro:
        raise Indisponivel(str(erro)) from erro
    except Exception as erro:
        logging.exception("A pergunta ao vivo falhou")
        raise Indisponivel(FORA_DO_AR) from erro
    if falhou:
        logging.error("A pergunta ao vivo falhou: %s", execucao.erro)
        raise Indisponivel(FORA_DO_AR)
    return execucao.para_gravar() | {"restam": restam}
