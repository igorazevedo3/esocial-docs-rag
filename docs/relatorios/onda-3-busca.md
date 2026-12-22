# Onda 3: medir a busca

Gerado por `uv run python -m evals.relatorio_busca` a partir dos resultados. Não edite à mão.

Como ler: **recall@5** é a parte das fontes da pergunta que aparece entre os 5 primeiros trechos. **MRR** fica perto de 1 quando a primeira fonte certa vem em 1º lugar. **Recall em 2.000 tokens** usa o mesmo volume de texto em todos os cortes, para o corte com trechos maiores não levar vantagem. Uma fonte **perdida** está fora dos 5 primeiros, com a etapa culpada. A latência é o tempo de espera de quem pergunta, e o custo é o do embedding da pergunta. Os rerankers rodam na CPU, sem custo de API.

## Melhor busca: item · hibrida · 3-small

- recall@5 0,80 (meta 0,85) e MRR 0,71 (meta 0,70).
- Regra: mais fontes entre as 5 primeiras. Até 2 fontes de diferença é empate, e vence a mais rápida.
- A que mais acertou foi item · hibrida · mlateon · 3-small, com 34 fontes contra 32, e latência mediana de 0,33 s.
- item · vetorial · 3-small teve as mesmas 32 fontes e perdeu o desempate por 0,3 ms, o que é ruído de medição. Na prática, as duas empatam.

## Matriz

Execução de 2026-12-22 09:22 UTC, commit `543b5ae`, 27 perguntas, máquina com 4 núcleos. Dados: [`busca-matriz-2026-12-22.json`](../../evals/resultados/busca-matriz-2026-12-22.json). Havia arquivos sem commit no fim da execução. Veja as [decisões](../decisoes.md).

| Configuração | Fontes no top 5 | recall@5 | recall@20 | MRR | recall em 2.000 tokens | Perdidas: leitura / busca / ordenação | Latência p50 / p95 | Custo por pergunta |
| --- | ---: | ---: | ---: | ---: | ---: | :---: | ---: | ---: |
| tamanho · vetorial · 3-small | 24 de 39 | 0,67 | 0,81 | 0,58 | 0,57 | 0 / 6 / 9 | 0,22 s / 0,56 s | US$ 0.0000007 |
| tamanho · bm25 | 28 de 39 | 0,70 | 0,93 | 0,61 | 0,65 | 0 / 1 / 10 | 0,00 s / 0,00 s | US$ 0.0000000 |
| tamanho · hibrida · 3-small | 29 de 39 | 0,78 | 0,91 | 0,66 | 0,69 | 0 / 1 / 9 | 0,22 s / 0,56 s | US$ 0.0000007 |
| item · vetorial · 3-small | 32 de 39 | 0,83 | 0,94 | 0,65 | 0,89 | 0 / 1 / 6 | 0,23 s / 0,58 s | US$ 0.0000007 |
| item · bm25 | 31 de 39 | 0,80 | 0,91 | 0,68 | 0,89 | 0 / 1 / 7 | 0,00 s / 0,00 s | US$ 0.0000000 |
| **item · hibrida · 3-small** | 32 de 39 | 0,80 | 0,94 | 0,71 | 0,87 | 0 / 0 / 7 | 0,23 s / 0,57 s | US$ 0.0000007 |
| tamanho · hibrida · mlateon · 3-small | 33 de 39 | 0,85 | 0,91 | 0,85 | 0,81 | 0 / 1 / 5 | 0,35 s / 0,89 s | US$ 0.0000007 |
| item · hibrida · mlateon · 3-small | 34 de 39 | 0,87 | 0,94 | 0,74 | 0,94 | 0 / 0 / 5 | 0,33 s / 0,80 s | US$ 0.0000007 |
| tamanho · hibrida · bge · 3-small | 33 de 39 | 0,85 | 0,91 | 0,88 | 0,80 | 0 / 1 / 5 | 12,20 s / 24,38 s | US$ 0.0000007 |
| item · hibrida · bge · 3-small | 34 de 39 | 0,87 | 0,94 | 0,79 | 0,89 | 0 / 0 / 5 | 6,77 s / 12,86 s | US$ 0.0000007 |

## Escolha do embedding

Execução de 2026-12-22 09:05 UTC, commit `2d00b8f`, 27 perguntas, máquina com 4 núcleos. Dados: [`busca-embeddings-2026-12-22.json`](../../evals/resultados/busca-embeddings-2026-12-22.json).

| Configuração | Fontes no top 5 | recall@5 | recall@20 | MRR | recall em 2.000 tokens | Perdidas: leitura / busca / ordenação | Latência p50 / p95 | Custo por pergunta |
| --- | ---: | ---: | ---: | ---: | ---: | :---: | ---: | ---: |
| tamanho · vetorial · 3-small | 24 de 39 | 0,67 | 0,81 | 0,58 | 0,57 | 0 / 6 / 9 | 0,23 s / 0,43 s | US$ 0.0000007 |
| tamanho · hibrida · 3-small | 29 de 39 | 0,78 | 0,91 | 0,66 | 0,69 | 0 / 1 / 9 | 0,23 s / 0,43 s | US$ 0.0000007 |
| item · vetorial · 3-small | 32 de 39 | 0,83 | 0,94 | 0,65 | 0,89 | 0 / 1 / 6 | 0,24 s / 0,45 s | US$ 0.0000007 |
| item · hibrida · 3-small | 32 de 39 | 0,80 | 0,94 | 0,71 | 0,87 | 0 / 0 / 7 | 0,24 s / 0,45 s | US$ 0.0000007 |
| tamanho · vetorial · 3-large | 23 de 39 | 0,59 | 0,81 | 0,48 | 0,50 | 0 / 5 / 11 | 0,25 s / 0,50 s | US$ 0.0000044 |
| tamanho · hibrida · 3-large | 26 de 39 | 0,69 | 0,89 | 0,62 | 0,63 | 0 / 0 / 13 | 0,25 s / 0,51 s | US$ 0.0000044 |
| item · vetorial · 3-large | 35 de 39 | 0,89 | 0,96 | 0,77 | 0,94 | 0 / 1 / 3 | 0,26 s / 0,61 s | US$ 0.0000044 |
| item · hibrida · 3-large | 34 de 39 | 0,87 | 0,94 | 0,78 | 0,89 | 0 / 0 / 5 | 0,26 s / 0,52 s | US$ 0.0000044 |

Escolhido: `text-embedding-3-small`. A regra soma as fontes da busca vetorial nos dois cortes. O `3-large` só vence se passar por mais de 2 fontes.

## Fontes perdidas na melhor busca (item · hibrida · 3-small)

| Pergunta | Tipo | Fonte | Posição | Etapa culpada |
| --- | --- | --- | ---: | --- |
| D02 | direta | 13.2026 S-2221 Quem está obrigado | 6 | ordenação |
| D04 | direta | 13.2026 S-1298 1.1 | 11 | ordenação |
| T05 | termo_exato | 13.2026 S-1200 18.1 | 10 | ordenação |
| T06 | termo_exato | 13.2026 Capítulo I 21.3 | 25 | ordenação |
| M01 | duas_secoes | 13.2026 S-2200 10.10 | 10 | ordenação |
| M05 | duas_secoes | 13.2026 S-1200 18.1 | 52 | ordenação |
| F03 | data_do_fato | 13.2026 S-2200 10.12 | 8 | ordenação |

## Por tipo de pergunta, na melhor busca

Com poucas perguntas por tipo, estes números são só indicativos.

| Tipo | Perguntas | recall@5 | MRR |
| --- | ---: | ---: | ---: |
| data_do_fato | 3 | 0,67 | 0,49 |
| direta | 6 | 0,75 | 0,48 |
| duas_secoes | 6 | 0,83 | 1,00 |
| termo_exato | 6 | 0,67 | 0,57 |
| versoes | 6 | 1,00 | 0,92 |

## Preparo do mLateOn

Tempo para calcular os vetores dos trechos candidatos, feito uma vez e guardado em disco. Não entra na latência.

- tamanho · hibrida · mlateon · 3-small: 4,8 min
- item · hibrida · mlateon · 3-small: 2,7 min
