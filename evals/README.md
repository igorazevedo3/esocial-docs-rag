# Como o assistente é medido

O resumo está no [README](../README.pt.md). Aqui ficam as perguntas, os números de cada etapa e os comandos para repetir.

## As perguntas

| Conjunto | Perguntas | Para que serve |
| --- | ---: | --- |
| [Desenvolvimento](gabarito/desenvolvimento.yaml) | 32, sendo 5 sem resposta no manual | Comparar versões |
| [Dia a dia](gabarito/dia-a-dia.yaml) | 10 | Perguntas como o RH fala, sem citar o evento |
| [Caso não dito](gabarito/casos.yaml) | 6 | A resposta depende de algo que a pessoa não disse |
| [Reservadas](gabarito/reservado.yaml) | 16, sendo 3 sem resposta no manual | A prova final, 3 vezes cada. Ficaram fora do repositório até rodar, em 22/12/2026 |

Cada pergunta traz a fonte no manual e os fatos que a resposta precisa ter. Os arquivos foram congelados com um código de conferência (hash) antes de medir.

## Como uma resposta é julgada

1. **O código confere** se a frase citada existe no manual, na versão certa.
2. **Um modelo mais forte** (`gpt-6.1-terra`) diz quais fatos vieram e se cada citação sustenta a afirmação. A regra que decide se está certa fica no código.
3. **Uma pessoa confere** toda suspeita de citação e diz se é grave ou leve.

## Resultados da busca

Com as 27 perguntas de desenvolvimento que têm fonte, a busca atual põe 35 de 39 fontes entre os 5 primeiros trechos (recall@5 de 0,89, MRR de 0,77). Usa só a busca por sentido, com o `text-embedding-3-large`. A escolhida na onda 3, híbrida com o `3-small`, ficava em 32 (0,80 e 0,71). Nas perguntas do dia a dia, a primeira busca ainda acha só 5 de 15 fontes, e a busca extra resolve a maior parte do resto. Veja o [relatório completo](../docs/relatorios/onda-3-busca.md), com as 10 configurações. Nas reservadas, a busca pôs 16 de 19 fontes entre as 5 primeiras (0,85 arredondado, abaixo da meta por uma fração, e MRR de 0,68).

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

- **As instruções foram ajustadas olhando estas perguntas.** Nas 16 reservadas, o resultado foi menor.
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

Nas do dia a dia, a atual teve mais 2 leves. Leve é a que não levaria a pessoa a fazer algo errado. As duas versões foram medidas em horas diferentes, e os números variam alguns pontos entre rodadas. A fidelidade desta versão, medida na primeira rodada com as 42 perguntas, é de 0,95.

**Na prova final, com as reservadas, o assistente não atingiu a meta.** Acertou 38 de 48, com 2 citações graves. A tabela está no [README](../README.pt.md#a-prova-final), e os dados, em [onda-7](resultados/onda-7).

Veja os relatórios da [onda 5](../docs/relatorios/onda-5-resposta.md) e da [onda 5b](../docs/relatorios/onda-5b-citacoes.md), e os dados das ondas [6b](resultados/onda-6b) e [6c](resultados/onda-6c). Para repetir:

```bash
uv run --env-file .env python -m evals.resposta --configs agentic-conferido
uv run --env-file .env --group juiz python -m evals.juiz    # cerca de US$ 0,09 com --sem-ragas. O Ragas gasta mais, e o valor fica registrado
uv run python -m evals.conferir                             # a conferência às cegas
uv run python -m evals.relatorio_resposta
```
