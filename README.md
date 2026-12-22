# Assistente do Manual do eSocial

Em construção. Um assistente que responde perguntas sobre o Manual de Orientação do eSocial, cita de onde tirou cada resposta e diz quando não encontrou. O foco é diagnosticar e medir a busca.

- [Expectativas](docs/01-expectativas.md), [desenho](docs/02-desenho.md) e [tecnologias](docs/03-stack.md)
- [Especificação e metas](docs/especificacao.md), definidas antes do código
- [Plano em ondas](docs/plano.md)

## O que já funciona

A leitura do manual e a busca. Ainda não há resposta escrita, só os trechos encontrados. Precisa de Docker e de uma chave da OpenAI.

```bash
cp .env.example .env    # preencha a OPENAI_API_KEY
docker compose up       # baixa o manual, liga o banco e indexa em cerca de 1 minuto

# em outro terminal, quando a indexação terminar
docker compose run --rm app buscar "Alterei a jornada de um empregado. O que envio?"
```

O resultado mostra a posição de cada trecho na busca por sentido (vetorial), na busca por palavra (BM25) e na lista final. Com `--modo`, `--chunking` e `--versao`, dá para comparar configurações.

Para desenvolver, use o [uv](https://docs.astral.sh/uv/):

```bash
uv sync
docker compose up -d banco
uv run --env-file .env python -m assistente indexar
./scripts/verify.sh
```

Veja o [relatório da leitura](docs/relatorios/onda-1-leitura.md) e as [decisões](docs/decisoes.md).

## Fonte

O manual é publicado pelo [governo federal](https://www.gov.br/esocial/pt-br/documentacao-tecnica) sob licença CC BY-ND 3.0. Este repositório não redistribui o arquivo.
