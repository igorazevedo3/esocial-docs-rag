"""O que só a página pública usa: o banco remoto, o manual guardado nele e o limite de perguntas.

A `DATABASE_URL_PUBLICO` liga tudo isso de uma vez. Assim, a chave paga nunca fica no ar sem limite.
"""

import hashlib
import hmac
import ipaddress
import json
import os
from dataclasses import asdict

from assistente import banco
from assistente.busca import IndiceIncompleto
from assistente.embeddings import MODELO
from assistente.itens import Item, Linha, montar_itens

POR_VISITANTE = 5
POR_DIA = 50
PROPRIAS_POR_VISITANTE = 20
PROPRIAS_POR_DIA = 300
"""Com a chave do visitante, a pergunta não gasta a da página. Este teto só protege o banco."""
PROPRIA = "propria:"
"""Vem antes do código do visitante na tabela `uso`, para separar as duas contas."""
CHUNKING = "item"
LOTE = 200
TRAVA = 8_020_126
"""Número fixo e arbitrário, que identifica esta trava no Postgres."""

TABELAS = """
CREATE TABLE IF NOT EXISTS manuais (versao text PRIMARY KEY, linhas jsonb NOT NULL);
CREATE TABLE IF NOT EXISTS uso (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    visitante text NOT NULL,
    devolvida boolean NOT NULL DEFAULT false,
    criada_em timestamptz NOT NULL DEFAULT now()
);
"""


class LimiteAtingido(Exception):
    """A mensagem pode ir direto para a tela."""


def endereco() -> str | None:
    return os.environ.get("DATABASE_URL_PUBLICO") or None


def identificar(ip: str | None, sessao: str) -> str:
    """Um código que não revela o IP. Sem um IP de internet, vale a sessão, e o teto do dia segura o resto."""
    try:
        lido = ipaddress.ip_address(ip or "")
    except ValueError:
        lido = None
    origem = f"sessao:{sessao}"
    if lido and lido.is_global:
        # No IPv6, a mesma casa troca de endereço dentro do mesmo /64.
        origem = str(ipaddress.ip_network((lido, 64), strict=False)) if lido.version == 6 else str(lido)
    # O endereço do banco tem uma senha. Sem ela, daria para descobrir o IP testando todos.
    return hmac.new((endereco() or "").encode(), origem.encode(), hashlib.sha256).hexdigest()[:32]


def reservar(conexao: banco.Conexao, visitante: str, propria: bool = False) -> tuple[int, int]:
    """Conta a pergunta antes de gastar. Devolve o número da reserva e quantas o visitante ainda tem.

    A pergunta com a chave do visitante (`propria`) tem outra conta, e nunca ocupa o lugar de uma grátis.

    A trava faz duas perguntas simultâneas passarem uma de cada vez. O commit antes dela é necessário: com uma
    transação já aberta, ela só seria solta no fim da resposta.
    """
    por_visitante, por_dia = (
        (PROPRIAS_POR_VISITANTE, PROPRIAS_POR_DIA) if propria else (POR_VISITANTE, POR_DIA)
    )
    visitante = f"{PROPRIA}{visitante}" if propria else visitante
    conexao.commit()
    with conexao.transaction():
        conexao.execute("SELECT pg_advisory_xact_lock(%s)", (TRAVA,))
        conexao.execute("DELETE FROM uso WHERE criada_em <= now() - interval '24 hours'")
        contagem = conexao.execute(
            """SELECT count(*), count(*) FILTER (WHERE visitante = %s AND NOT devolvida)
               FROM uso WHERE starts_with(visitante, %s) = %s""",
            (visitante, PROPRIA, propria),
        ).fetchone()
        assert contagem is not None
        total, minhas = contagem
        seguir = "" if propria else " Para continuar agora, use a sua chave da OpenAI."
        if minhas >= por_visitante:
            raise LimiteAtingido(f"Você já fez as {por_visitante} perguntas que cabem em 24 horas.{seguir}")
        if total >= por_dia:
            raise LimiteAtingido(f"As perguntas de hoje acabaram para todos os visitantes.{seguir}")
        nova = conexao.execute(
            "INSERT INTO uso (visitante) VALUES (%s) RETURNING id", (visitante,)
        ).fetchone()
        assert nova is not None
    return nova[0], por_visitante - minhas - 1


def devolver(conexao: banco.Conexao, reserva: int) -> None:
    """A falha não desconta do visitante, mas continua no total do dia, porque pode ter gasto."""
    conexao.rollback()
    conexao.execute("UPDATE uso SET devolvida = true WHERE id = %s", (reserva,))
    conexao.commit()


def ler_itens(conexao: banco.Conexao, versao: str) -> list[Item]:
    """O mesmo resultado de ler o PDF, sem precisar dele no servidor."""
    linha = conexao.execute("SELECT linhas FROM manuais WHERE versao = %s", (versao,)).fetchone()
    if linha is None:
        raise IndiceIncompleto(f"O manual {versao} não está no banco público. Rode antes o comando publicar.")
    return montar_itens([Linha(**x) for x in linha[0]], versao)


def publicar(origem: banco.Conexao, destino: banco.Conexao, manuais: dict[str, list[Linha]]) -> None:
    """Copia o índice pronto para o banco público. Não chama a OpenAI, e pode rodar de novo à vontade."""
    destino.execute(TABELAS)
    destino.commit()
    for versao, linhas in manuais.items():
        trechos = banco.ler_trechos(origem, versao, CHUNKING)
        if not trechos or banco.sem_vetor(origem, versao, CHUNKING, MODELO):
            raise IndiceIncompleto(f"O índice da versão {versao} está incompleto aqui. Rode antes o indexar.")
        banco.guardar_trechos(destino, list(trechos.values()))
        destino.execute(
            "INSERT INTO manuais VALUES (%s, %s) ON CONFLICT (versao) DO UPDATE SET linhas = excluded.linhas",
            (versao, json.dumps([asdict(x) for x in linhas])),
        )
        destino.commit()
        faltam = banco.sem_vetor(destino, versao, CHUNKING, MODELO)
        for i in range(0, len(faltam), LOTE):
            banco.guardar_vetores(destino, MODELO, banco.ler_vetores(origem, MODELO, faltam[i : i + LOTE]))
            destino.commit()
        print(f"{versao}: {len(trechos)} trechos no banco público, {len(faltam)} vetores copiados agora")
