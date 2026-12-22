# Onda 5: agentic e a qualidade da resposta

Gerado por `uv run python -m evals.relatorio_resposta`. Não edite à mão.

Execução de 2026-12-22T17:31:09+00:00, commit `62653d2`, 32 perguntas de desenvolvimento. Responde: `gpt-6-luna`. Julga: `gpt-6.1-terra`. Dados: [respostas](../../evals/resultados/resposta-2026-12-22-1731.json) e [notas](../../evals/resultados/juiz-2026-12-22-1731.json).

Igor conferiu 15 de 15 notas às cegas e concordou com o juiz em 10. O mínimo é 13. **As notas ainda não valem.**

Antes desta, houve 1 conferência(s) sem o mínimo: [conferencia-2026-12-22-1428](../../evals/resultados/conferencia-2026-12-22-1428.json).

Discordâncias: ingenuo M01, melhor-busca M05, melhor-busca V04, melhor-busca F03, ingenuo M04.

Suspeitas de trava confirmadas: ingenuo T04 citacao_nao_sustenta, melhor-busca F03 citacao_nao_sustenta, agentic M02 citacao_nao_sustenta, agentic V01 citacao_nao_sustenta.

## Vencedora provisória: agentic

Regra: maior correção entre as que não violam travas. Até 2 perguntas é empate, e vence a mais barata.

| Configuração | Certas | Fidelidade | Recusa indevida | Recusa certa | Suspeitas de trava | Custo médio | Latência p50 / p95 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| ingenuo | 19 de 32 (59%) | 0,82 | 5 de 27 | 5 de 5 | 7 | US$ 0,00048 | 2,0 s / 3,7 s |
| melhor-busca | 20 de 32 (62%) | 0,93 | 4 de 27 | 5 de 5 | 4 | US$ 0,00033 | 1,9 s / 3,4 s |
| **agentic** | 27 de 32 (84%) | 0,91 | 1 de 27 | 5 de 5 | 6 | US$ 0,00057 | 3,5 s / 7,1 s |
| Meta | 80% | 0,90 | até 10% | todas | nenhuma confirmada | US$ 0,01 | não bloqueia |

O agentic fez a busca extra em 11 das 32 perguntas. A latência foi medida com 4 perguntas ao mesmo tempo.

## Onde o agentic ganha e perde

Respostas certas por tipo. Com poucas perguntas por tipo, os números são só indicativos.

| Tipo | Perguntas | ingenuo | melhor-busca | agentic |
| --- | ---: | ---: | ---: | ---: |
| direta | 6 | 6 | 6 | 6 |
| termo_exato | 6 | 3 | 4 | 4 |
| duas_secoes | 6 | 1 | 2 | 3 |
| versoes | 6 | 1 | 1 | 6 |
| data_do_fato | 3 | 3 | 2 | 3 |
| sem_resposta | 5 | 5 | 5 | 5 |

## O que o juiz marcou como errado em agentic

| Pergunta | Tipo | O que faltou |
| --- | --- | --- |
| M01 | duas_secoes | A resposta não orienta usar os códigos de jornada válidos a partir de 16/12/2026. |
| M04 | duas_secoes | A resposta não informa a exceção para o MEI que já enviou S-1299 com movimento. |
| M06 | duas_secoes | A resposta não informa que o S-2405 também não pode ser usado. |
| T01 | termo_exato | A resposta não informa que é o último dia trabalhado antes do acidente. |
| T06 | termo_exato | A resposta não menciona o desconto da parcela do empréstimo. A resposta não menciona o nome eConsignado. |
