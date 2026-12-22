"""O Postgres guarda os trechos e os vetores. É a única fonte da busca."""

import json
import os
from dataclasses import asdict
from typing import Any

import numpy as np
import psycopg
from pgvector.psycopg import register_vector

from assistente.trechos import Origem, Trecho

Conexao = psycopg.Connection[Any]

ENDERECO = "postgresql://esocial:esocial@localhost:5433/esocial"
"""O banco do docker-compose.yml, que só aceita conexões da própria máquina."""

# O vetor fica em outra tabela porque o mesmo trecho pode ter um vetor de cada modelo de embedding.
TABELAS = """
CREATE EXTENSION IF NOT EXISTS vector;
CREATE TABLE IF NOT EXISTS trechos (
    id text PRIMARY KEY,
    versao text NOT NULL,
    chunking text NOT NULL,
    cabecalho text NOT NULL,
    texto text NOT NULL,
    origens jsonb NOT NULL
);
CREATE INDEX IF NOT EXISTS trechos_versao_chunking ON trechos (versao, chunking);
CREATE TABLE IF NOT EXISTS vetores (
    trecho_id text NOT NULL REFERENCES trechos (id) ON DELETE CASCADE,
    modelo text NOT NULL,
    vetor vector NOT NULL,
    PRIMARY KEY (trecho_id, modelo)
);
"""


def conectar(endereco: str | None = None) -> Conexao:
    conexao = psycopg.connect(endereco or os.environ.get("DATABASE_URL", ENDERECO), connect_timeout=10)
    conexao.execute(TABELAS)
    conexao.commit()
    register_vector(conexao)
    return conexao


def guardar_trechos(conexao: Conexao, trechos: list[Trecho]) -> None:
    """Deixa no banco exatamente estes trechos, para a versão e o chunking deles. Os antigos saem."""
    versao, chunking = trechos[0].versao, trechos[0].chunking
    with conexao.transaction(), conexao.cursor() as cursor:
        cursor.execute(
            "DELETE FROM trechos WHERE versao = %s AND chunking = %s AND NOT id = ANY(%s)",
            (versao, chunking, [t.id for t in trechos]),
        )
        cursor.executemany(
            "INSERT INTO trechos VALUES (%s, %s, %s, %s, %s, %s) ON CONFLICT (id) DO NOTHING",
            [
                (t.id, versao, chunking, t.cabecalho, t.texto, json.dumps([asdict(o) for o in t.origens]))
                for t in trechos
            ],
        )


def ler_trechos(conexao: Conexao, versao: str, chunking: str) -> dict[str, Trecho]:
    linhas = conexao.execute(
        "SELECT id, cabecalho, texto, origens FROM trechos WHERE versao = %s AND chunking = %s ORDER BY id",
        (versao, chunking),
    )
    return {
        id_: Trecho(versao, chunking, cabecalho, texto, tuple(Origem(**o) for o in origens))
        for id_, cabecalho, texto, origens in linhas
    }


def sem_vetor(conexao: Conexao, versao: str, chunking: str, modelo: str) -> list[str]:
    linhas = conexao.execute(
        """SELECT id FROM trechos t WHERE versao = %s AND chunking = %s
           AND NOT EXISTS (SELECT 1 FROM vetores v WHERE v.trecho_id = t.id AND v.modelo = %s) ORDER BY id""",
        (versao, chunking, modelo),
    )
    return [id_ for (id_,) in linhas]


def guardar_vetores(conexao: Conexao, modelo: str, vetores: dict[str, list[float]]) -> None:
    with conexao.transaction(), conexao.cursor() as cursor:
        cursor.executemany(
            "INSERT INTO vetores VALUES (%s, %s, %s) ON CONFLICT DO NOTHING",
            [(id_, modelo, np.array(vetor, dtype=np.float32)) for id_, vetor in vetores.items()],
        )


def ler_vetores(conexao: Conexao, modelo: str, ids: list[str]) -> dict[str, list[float]]:
    linhas = conexao.execute(
        "SELECT trecho_id, vetor::real[] FROM vetores WHERE modelo = %s AND trecho_id = ANY(%s)",
        (modelo, ids),
    )
    return dict(linhas.fetchall())


def mais_parecidos(
    conexao: Conexao, versao: str, chunking: str, modelo: str, vetor: list[float], quantos: int
) -> list[str]:
    """Compara a pergunta com todos os trechos da versão. O operador <=> é a distância de cosseno."""
    linhas = conexao.execute(
        """SELECT t.id FROM trechos t JOIN vetores v ON v.trecho_id = t.id
           WHERE t.versao = %s AND t.chunking = %s AND v.modelo = %s
           ORDER BY v.vetor <=> %s, t.id LIMIT %s""",
        (versao, chunking, modelo, np.array(vetor, dtype=np.float32), quantos),
    )
    return [id_ for (id_,) in linhas]
