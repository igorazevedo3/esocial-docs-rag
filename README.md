# Assistente do Manual do eSocial

Em construção. Um assistente que responde perguntas sobre o Manual de Orientação do eSocial, cita de onde tirou cada resposta e diz quando não encontrou. O foco é diagnosticar e medir a busca.

- [Expectativas](docs/01-expectativas.md), [desenho](docs/02-desenho.md) e [tecnologias](docs/03-stack.md)
- [Especificação e metas](docs/especificacao.md), definidas antes do código
- [Plano em ondas](docs/plano.md)

## O que já funciona

A leitura do manual: o PDF vira uma lista de itens com seção, número e página. Precisa do [uv](https://docs.astral.sh/uv/).

```bash
uv sync
uv run python -m assistente ler
uv run python -m assistente mostrar 13.2026 S-2206 1.6
```

O primeiro comando `ler` baixa os dois PDFs do gov.br e leva cerca de um minuto. Veja o [relatório da leitura](docs/relatorios/onda-1-leitura.md) e as [decisões](docs/decisoes.md).

## Fonte

O manual é publicado pelo [governo federal](https://www.gov.br/esocial/pt-br/documentacao-tecnica) sob licença CC BY-ND 3.0. Este repositório não redistribui o arquivo.
