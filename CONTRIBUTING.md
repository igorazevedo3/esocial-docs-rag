# Contributing

[Em português](#como-contribuir)

**You can clone, fork and adapt eSocial Docs RAG freely, under the [MIT license](LICENSE). Pull requests are welcome, and only the owner merges them.**

## Before you start

- **Small fix or typo:** open the pull request directly.
- **New feature or a change in behavior:** open an [issue](https://github.com/igorazevedo3/esocial-docs-rag/issues) first, so you do not work on something that will not be merged.
- **Changes to the prompts, the search or the models in `assistente/`:** open an issue first. The published scores were measured with the current version, and a change needs a new paid evaluation, which the owner runs.
- **Security problem:** follow [SECURITY.md](SECURITY.md).

## Step by step

1. Fork the repository and create a branch.
2. Install [uv](https://docs.astral.sh/uv/).
3. Make the change, with a test when it changes behavior.
4. Run the same check as CI. It needs no key and costs nothing. Without Postgres and the manual's PDFs, some tests are skipped. CI runs the Postgres ones.

```bash
./scripts/verify.sh
```

5. Open the pull request and fill in the template. Portuguese or English, as you prefer.

## What happens next

- On a pull request from outside, CI only runs after the owner approves it.
- `main` only accepts pull requests with green CI. This also applies to the owner.
- There is no deadline for the review.

## Rules

- Never commit a key, a password, a `.env` file or personal data. GitHub blocks known key formats on push.
- One topic per pull request.
- Code, comments and docs are in Portuguese. Follow the style of the file you are editing.
- Do not skip or delete a failing test.
- Your contribution is published under the same MIT license. The IAMV Consulting name and logo are not covered by it.

---

# Como contribuir

**Você pode clonar, fazer fork e adaptar o eSocial Docs RAG à vontade, sob a [licença MIT](LICENSE). Pull requests são bem-vindos, e só o dono faz o merge.**

## Antes de começar

- **Correção pequena ou erro de texto:** abra o pull request direto.
- **Função nova ou mudança de comportamento:** abra uma [issue](https://github.com/igorazevedo3/esocial-docs-rag/issues) antes, para não trabalhar em algo que não vai entrar.
- **Mudança em instruções, busca ou modelos em `assistente/`:** abra uma issue antes. As notas publicadas foram medidas com a versão atual, e uma mudança pede uma avaliação nova e paga, que o dono roda.
- **Problema de segurança:** siga o [SECURITY.md](SECURITY.md).

## Passo a passo

1. Faça um fork e crie uma branch.
2. Instale o [uv](https://docs.astral.sh/uv/).
3. Faça a mudança, com teste quando ela altera o comportamento.
4. Rode a mesma checagem do CI. Ela não pede chave nem tem custo. Sem o Postgres e os PDFs do manual, alguns testes são pulados. O CI roda os do Postgres.

```bash
./scripts/verify.sh
```

5. Abra o pull request e preencha o modelo, em português ou inglês.

## O que acontece depois

- Em pull request de fora, o CI só roda depois que o dono aprova.
- A `main` só aceita pull request com CI verde. Isso vale também para o dono.
- Não há prazo para a revisão.

## Regras

- Nunca envie chave, senha, arquivo `.env` ou dado pessoal. O GitHub bloqueia formatos de chave conhecidos no push.
- Um assunto por pull request.
- Código, comentários e docs são em português. Siga o estilo do arquivo que você está editando.
- Não pule nem apague teste que está falhando.
- A sua contribuição sai sob a mesma licença MIT. O nome e o logo da IAMV Consulting não entram nela.
