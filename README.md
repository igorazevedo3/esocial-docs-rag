# Assistente do Manual do eSocial

Em construção. Um assistente que responde perguntas sobre o Manual de Orientação do eSocial, cita de onde tirou cada resposta e diz quando não encontrou. O foco é diagnosticar e medir a busca.

- [Expectativas](docs/01-expectativas.md), [desenho](docs/02-desenho.md) e [tecnologias](docs/03-stack.md)
- [Especificação e metas](docs/especificacao.md), definidas antes do código
- [Plano em ondas](docs/plano.md)

## O que já funciona

O assistente responde no terminal, com citação conferida, ou diz que não encontrou. Precisa de Docker e de uma chave da OpenAI.

```bash
cp .env.example .env    # preencha a OPENAI_API_KEY
docker compose up       # baixa o manual, liga o banco e indexa em cerca de 1 minuto

# em outro terminal, quando a indexação terminar
docker compose run --rm app perguntar "Até quando comunico um acidente de trabalho?"
docker compose run --rm app buscar "Alterei a jornada de um empregado. O que envio?"
```

O `perguntar` busca 5 trechos, escreve com o `gpt-6-luna` e confere cada citação no texto do manual. Uma frase que não existe volta para correção uma vez e depois vira recusa. Com `--diagnostico`, aparecem a busca e a conferência. Com `--config agentic`, ele compara versões e pode buscar mais uma vez. Cada pergunta fica registrada em `dados/execucoes.jsonl`, com tokens, custo e tempo. Se o `.env` tiver as chaves do [Langfuse](https://langfuse.com), vai também para lá.

O `buscar` mostra a posição de cada trecho na busca por sentido (vetorial), na busca por palavra (BM25) e na lista final. Com `--modo`, `--chunking` e `--versao`, dá para comparar configurações.

Para desenvolver, use o [uv](https://docs.astral.sh/uv/):

```bash
uv sync
docker compose up -d banco
uv run --env-file .env python -m assistente indexar
./scripts/verify.sh
```

## Resultados da busca

Com as 27 perguntas de desenvolvimento que têm fonte, a melhor busca pela regra põe 32 de 39 fontes entre os 5 primeiros trechos (recall@5 de 0,80, MRR de 0,71). Com o reranker mLateOn, são 34 (0,87). Veja o [relatório completo](docs/relatorios/onda-3-busca.md), com as 10 configurações. As 16 perguntas reservadas só rodam no lançamento.

Para repetir a medição, com os rerankers locais (modo completo):

```bash
uv sync --extra completo
uv run --env-file .env python -m evals.busca embeddings
uv run --env-file .env python -m evals.busca matriz     # cerca de 20 minutos na primeira vez
uv run python -m evals.relatorio_busca
```

## Resultados da resposta

Três configurações respondem as 32 perguntas de desenvolvimento: a ingênua, a com a melhor busca e a agentic, que decide se o que achou basta e pode buscar mais uma vez. Um modelo mais forte dá as notas. Elas só entram aqui depois que uma pessoa conferir 15 às cegas. Veja o [relatório](docs/relatorios/onda-5-resposta.md). Para repetir:

```bash
uv run --env-file .env python -m evals.resposta
uv run --env-file .env --group juiz python -m evals.juiz    # US$ 0,39, mais o que o Ragas gastar
uv run python -m evals.conferir                             # a conferência às cegas
uv run python -m evals.relatorio_resposta
```

Veja o [relatório da leitura](docs/relatorios/onda-1-leitura.md) e as [decisões](docs/decisoes.md).

## Fonte

O manual é publicado pelo [governo federal](https://www.gov.br/esocial/pt-br/documentacao-tecnica) sob licença CC BY-ND 3.0. Este repositório não redistribui o arquivo.
