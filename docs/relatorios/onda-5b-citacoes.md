# Onda 5b: citação que sustenta a afirmação

Execuções de 2026-12-22, commit `7d41915`, 32 perguntas de desenvolvimento. Responde: `gpt-6-luna`. Julga: `gpt-6.1-terra`. Dados em [evals/resultados/onda-5b](../../evals/resultados/onda-5b).

**A conferência reduziu as suspeitas de citação de 3 para 1 e de 4 para 0, quase sem perder respostas certas.** O preço é mais tempo, mais custo e risco de recusar o que o manual responde.

> Depois desta medição, a busca extra passou a ler mais trechos (veja as [decisões](../decisoes.md)). Os números abaixo são de antes dessa mudança.

## Resultado

A rodada 1 é a publicada. A 2 mostra a variação.

| Rodada | Configuração | Certas | Suspeitas | Recusa indevida | Recusa certa | Fidelidade | Custo médio | Latência p50 / p95 |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| **1** | agentic | 27 de 32 | 3 | 1 de 27 | 5 de 5 | 0,95 | US$ 0,00035 | 4,2 s / 5,9 s |
| **1** | **agentic-conferido** | 27 de 32 | 1 | 1 de 27 | 5 de 5 | 0,90 | US$ 0,00089 | 6,5 s / 12,8 s |
| 2 | agentic | 27 de 32 | 4 | 0 de 27 | 5 de 5 | não medida | US$ 0,00034 | 4,0 s / 7,1 s |
| 2 | **agentic-conferido** | 26 de 32 | 0 | 4 de 27 | 5 de 5 | não medida | US$ 0,00102 | 7,0 s / 14,4 s |

A fidelidade da rodada 1 caiu de 0,95 para 0,90, no limite da meta. Ela e as suspeitas medem coisas diferentes: a fidelidade compara a resposta com todos os trechos lidos, e a suspeita, com as frases citadas.

## As três versões do revisor

Todas foram medidas nas mesmas 32 perguntas, duas rodadas cada. Só a última vale para a decisão.

| Versão | Certas | Suspeitas | Recusas indevidas |
| --- | ---: | ---: | ---: |
| Rigor único, commit `e00bf5b` | 25 e 25 | 0 e 1 | 3 e 3 |
| Rigor afrouxado, commit `f777eda` | 24 e 26 | 1 e 3 | 2 e 2 |
| **Essencial e extra separados, commit `7d41915`** | 27 e 26 | 1 e 0 | 1 e 4 |

## O que falta

**Igor confirmou a suspeita da rodada 1, V01, então a trava segue aberta.** O item 1.3 do S-2190, na versão 05.2025, só aponta descumprimento do registro de empregados "se optante pelo registro eletrônico". A resposta omitiu a condição e generalizou a regra.

Para Igor, a gravidade é baixa: os dois fatos do gabarito estão certos, a parte da anotação em CTPS também, e as versões não foram invertidas. A regra não distingue gravidade, e a trava só fecha com zero confirmadas.
