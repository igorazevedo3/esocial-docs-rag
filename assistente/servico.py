"""O único caminho entre uma pergunta e a resposta. O terminal, a API e a página passam por aqui."""

import logging
from collections.abc import Callable
from functools import cache
from typing import Any

import psycopg

from assistente import banco, llm, publico, rastro
from assistente.busca import Buscador, IndiceIncompleto
from assistente.chave import DoVisitante
from assistente.embeddings import FaltaChave, Gerador, conferir_chave, gerar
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


class PedeChave(Indisponivel):
    """A cota grátis acabou, ou a chave do visitante não serviu. Com outra chave, dá para continuar."""


def _quem_paga(chave: str | None) -> tuple[Gerador, llm.Modelo]:
    """Uma pergunta inteira usa uma chave só. Se a do visitante falhar, a do ambiente não entra no lugar."""
    if chave is None:
        conferir_chave()
        return gerar, llm.perguntar
    try:
        visitante = DoVisitante(chave)
    except ValueError as erro:
        raise PedeChave(str(erro)) from None
    return visitante.gerar, visitante.perguntar


def responder(
    pergunta: str,
    config: str = PADRAO,
    versao: str | None = None,
    avisar: Callable[[str], None] = lambda etapa: None,
    visitante: str = "",
    chave: str | None = None,
) -> dict[str, Any]:
    """Responde, grava em `dados/execucoes.jsonl` e devolve o mesmo registro que gravou.

    Na página pública, conta a pergunta no limite do visitante e não grava nada do que ele escreveu.
    A `chave` é a da OpenAI do visitante. Com ela, nada vai para o Langfuse.
    """
    with rastro.pausado(chave is not None):
        if endereco := publico.endereco():
            return _responder_em_publico(endereco, pergunta, config, versao, avisar, visitante, chave)
        return _responder_em_casa(pergunta, config, versao, avisar, chave)


def _responder_em_casa(
    pergunta: str, config: str, versao: str | None, avisar: Callable[[str], None], chave: str | None
) -> dict[str, Any]:
    try:
        vetores, modelo = _quem_paga(chave)
        with banco.conectar() as conexao:
            assistente = Assistente(lambda v, c: Buscador(conexao, v, c, vetores), _itens, modelo)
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
    chave: str | None,
) -> dict[str, Any]:
    """Como `responder`, com limite. O motivo de uma falha vai para o log, e não para a tela.

    A exceção é a falha da chave do visitante: só ele pode resolver, e por isso ela aparece.
    """
    propria = chave is not None
    try:
        vetores, modelo = _quem_paga(chave)
        with banco.conectar(endereco) as conexao:

            def buscador(v: str, corte: str) -> Buscador:
                # O índice público só muda com o comando publicar. Guardar poupa o tráfego do plano gratuito.
                novo = Buscador(conexao, v, corte, vetores, trechos=_trechos_publicos.get((v, corte)))
                _trechos_publicos[v, corte] = novo.trechos()
                return novo

            def itens(v: str) -> list[Item]:
                if v not in _itens_publicos:
                    _itens_publicos[v] = publico.ler_itens(conexao, v)
                return _itens_publicos[v]

            reserva, restam = publico.reservar(conexao, visitante, propria)
            falhou = True
            try:
                execucao = Assistente(buscador, itens, modelo).perguntar(pergunta, config, versao, avisar)
                falhou = execucao.erro not in (None, "", CANCELADA)
            finally:
                if falhou:
                    publico.devolver(conexao, reserva)
    except PedeChave:
        raise
    except publico.LimiteAtingido as erro:
        raise (Indisponivel if propria else PedeChave)(str(erro)) from erro
    except Exception as erro:
        logging.exception("A pergunta ao vivo falhou")
        raise Indisponivel(FORA_DO_AR) from erro
    if falhou:
        logging.error("A pergunta ao vivo falhou: %s", execucao.erro)
        if propria:
            raise PedeChave(str(execucao.erro))
        raise Indisponivel(FORA_DO_AR)
    return execucao.para_gravar() | ({} if propria else {"restam": restam})
