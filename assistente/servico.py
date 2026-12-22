"""O único caminho entre uma pergunta e a resposta. O terminal, a API e a página passam por aqui."""

from collections.abc import Callable
from functools import cache
from typing import Any

import psycopg

from assistente import banco, rastro
from assistente.busca import Buscador, IndiceIncompleto
from assistente.embeddings import FaltaChave, conferir_chave, gerar
from assistente.fontes import PdfDiferente
from assistente.leitura import itens_do_manual
from assistente.responder import PADRAO, Assistente

_itens = cache(itens_do_manual)


class Indisponivel(Exception):
    """Falta algo para responder. A mensagem diz o que é e pode ir direto para a tela."""


def responder(
    pergunta: str,
    config: str = PADRAO,
    versao: str | None = None,
    avisar: Callable[[str], None] = lambda etapa: None,
) -> dict[str, Any]:
    """Responde, grava em `dados/execucoes.jsonl` e devolve o mesmo registro que gravou."""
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
