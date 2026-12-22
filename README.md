# Assistente do Manual do eSocial

Em construção. Um assistente que responde perguntas sobre o Manual de Orientação do eSocial, cita de onde tirou cada resposta e diz quando não encontrou. O foco é diagnosticar e medir a busca.

- [Expectativas](docs/01-expectativas.md), [desenho](docs/02-desenho.md) e [tecnologias](docs/03-stack.md)
- [Especificação e metas](docs/especificacao.md), definidas antes do código
- [Plano em ondas](docs/plano.md)

## O que já funciona

O assistente responde em uma página, no terminal ou por API, com citação conferida, ou diz que não encontrou. Precisa de Docker e de uma chave da OpenAI.

```bash
cp .env.example .env    # preencha a OPENAI_API_KEY
docker compose up       # baixa o manual, liga o banco e indexa, por cerca de US$ 0,18
```

- **Página:** http://localhost:8501. Abre com exemplos gravados, que funcionam sem chave e com o banco desligado. Para perguntar, espere a indexação terminar. O **Modo técnico** mostra a posição de cada trecho em cada etapa da busca, o custo e o tempo.
- **API:** http://localhost:8010/docs, para testar no navegador. `POST /perguntar` responde, e `GET /exemplos/acidente` devolve um exemplo gravado.
- **Terminal:**

```bash
docker compose run --rm app exemplo acidente
docker compose run --rm app perguntar "Até quando comunico um acidente de trabalho?"
docker compose run --rm app buscar "Alterei a jornada de um empregado. O que envio?"
```

Os três usam o mesmo código e mostram o mesmo registro. As portas só atendem a sua máquina, e cada pergunta nova usa a sua chave, cerca de US$ 0,001.

O `perguntar` busca 5 trechos, decide se bastam, escreve com o `gpt-6-luna` e confere cada citação no texto do manual. Depois, uma segunda leitura confere se as frases citadas sustentam cada afirmação. O que falha volta para correção uma vez. Se falhar de novo, a informação extra é cortada, e a resposta que perde a parte principal vira recusa. Com `--diagnostico`, aparecem a busca e a conferência. Por padrão, ele compara versões quando a pergunta pede e pode buscar mais uma vez. Com `--config`, dá para usar as configurações mais simples. Cada pergunta fica registrada em `dados/execucoes.jsonl`, com tokens, custo e tempo. Se o `.env` tiver as chaves do [Langfuse](https://langfuse.com), vai também para lá.

O `buscar` mostra a posição de cada trecho na busca por sentido (vetorial), na busca por palavra (BM25) e na lista final. Com `--modo`, `--chunking` e `--versao`, dá para comparar configurações.

Para desenvolver, use o [uv](https://docs.astral.sh/uv/):

```bash
uv sync
docker compose up -d banco
uv run --env-file .env python -m assistente indexar
uv run --env-file .env streamlit run pagina.py
./scripts/verify.sh
```

## Resultados da busca

Com as 27 perguntas de desenvolvimento que têm fonte, a busca atual põe 35 de 39 fontes entre os 5 primeiros trechos (recall@5 de 0,89, MRR de 0,77). Usa só a busca por sentido, com o `text-embedding-3-large`. A escolhida na onda 3, híbrida com o `3-small`, ficava em 32 (0,80 e 0,71). Nas perguntas do dia a dia, a primeira busca ainda acha só 5 de 15 fontes, e a busca extra resolve a maior parte do resto. Veja o [relatório completo](docs/relatorios/onda-3-busca.md), com as 10 configurações. As 16 perguntas reservadas só rodam no lançamento.

Para repetir a medição, com os rerankers locais (modo completo):

```bash
uv sync --extra completo
uv run --env-file .env python -m evals.busca embeddings
uv run --env-file .env python -m evals.busca matriz     # cerca de 20 minutos na primeira vez
uv run python -m evals.relatorio_busca
```

## Resultados da resposta

Nas 32 perguntas de desenvolvimento, com um modelo mais forte dando as notas:

| Configuração | Certas | Fidelidade | Recusa indevida | Custo médio |
| --- | ---: | ---: | ---: | ---: |
| Ingênua: corte por tamanho, só vetorial | 19 (59%) | 0,82 | 5 de 27 | US$ 0,00048 |
| Melhor busca: corte por item, híbrida | 20 (62%) | 0,93 | 4 de 27 | US$ 0,00033 |
| **Agentic**: compara versões e pode buscar mais uma vez | **27 (84%)** | 0,91 | 1 de 27 | US$ 0,00057 |

As três recusaram as 5 perguntas que o manual não responde. O que estes números não dizem:

- **As instruções foram ajustadas olhando estas perguntas.** As 16 reservadas só rodam no lançamento, e o resultado pode ser menor.
- **O juiz passou na terceira conferência humana, às cegas:** 11, 10 e 15 de 15, com mínimo de 13. O juiz foi corrigido depois da primeira, e a tela, depois das duas primeiras.
- **Nas três, uma pessoa confirmou ao menos uma citação que não sustenta a afirmação.** Isso bloqueia o lançamento.

Por isso, o `agentic` ganhou a conferência de sustentação, que é o padrão atual. Medidos lado a lado, em duas rodadas:

| Configuração | Certas | Suspeitas de citação | Recusa indevida, de 27 | Custo médio |
| --- | ---: | ---: | ---: | ---: |
| Agentic | 27 e 27 | 3 e 4 | 1 e 0 | US$ 0,00035 e 0,00034 |
| **Agentic com conferência** | 27 e 26 | **1 e 0** | 1 e 4 | US$ 0,00089 e 0,00102 |

O preço é mais tempo e, na segunda rodada, mais recusas indevidas do que a meta de 10%. A suspeita que sobrou foi confirmada por uma pessoa, com gravidade baixa.

**Medida de novo na onda 6b, essa versão caiu para 24 e 26 certas,** com uma citação grave: a resposta deixava de avisar de um envio obrigatório. Nas 10 perguntas escritas como o RH fala, sem citar o evento, acertou 7.

**O padrão atual é a versão da onda 6c.** Ela troca a busca, e a busca extra pode pedir uma parte do evento pelo nome, como "Prazo de envio". Soma de duas rodadas, com a regra de aprovação escrita antes:

| Versão | 32 antigas, certas | 10 do dia a dia, certas | Recusa indevida | Citações que não sustentam, nas antigas | Custo médio |
| --- | ---: | ---: | ---: | ---: | ---: |
| Onda 6b | 50 de 64 (78%) | 7 de 10, uma rodada | 0 de 54 | 1 grave e 2 leves | US$ 0,0012 |
| **Atual** | **55 de 64 (86%)** | **19 de 20** | 0 de 54 | **1 leve** | US$ 0,0014 |

Nas do dia a dia, a atual teve mais 2 leves. Leve é a que não levaria a pessoa a fazer algo errado. As duas versões foram medidas em horas diferentes, e os números variam alguns pontos entre rodadas. A fidelidade desta versão ainda não foi medida.

O lançamento segue bloqueado até a rodada reservada, com a [regra da trava](docs/especificacao.md#travas).

Veja os relatórios da [onda 5](docs/relatorios/onda-5-resposta.md) e da [onda 5b](docs/relatorios/onda-5b-citacoes.md), e os dados das ondas [6b](evals/resultados/onda-6b) e [6c](evals/resultados/onda-6c). Para repetir:

```bash
uv run --env-file .env python -m evals.resposta --configs agentic-conferido
uv run --env-file .env --group juiz python -m evals.juiz    # cerca de US$ 0,09 com --sem-ragas. O Ragas gasta à parte
uv run python -m evals.conferir                             # a conferência às cegas
uv run python -m evals.relatorio_resposta
```

Veja o [relatório da leitura](docs/relatorios/onda-1-leitura.md) e as [decisões](docs/decisoes.md).

## Fonte

O manual é publicado pelo [governo federal](https://www.gov.br/esocial/pt-br/documentacao-tecnica) sob licença CC BY-ND 3.0. Este repositório não redistribui o arquivo.
