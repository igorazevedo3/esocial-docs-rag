# Onda 5: agentic e a qualidade da resposta

Gerado por `uv run python -m evals.relatorio_resposta`. Não edite à mão.

Execução de 2026-12-22T14:28:46+00:00, commit `5435fe4`, 32 perguntas de desenvolvimento. Responde: `gpt-6-luna`. Julga: `gpt-6.1-terra`. Dados: [respostas](../../evals/resultados/resposta-2026-12-22-1428.json) e [notas](../../evals/resultados/juiz-2026-12-22-1428.json).

**As notas ainda não valem.** Falta a conferência de Igor: 15 respostas, às cegas.

## Vencedora: agentic

Regra: maior correção entre as que não violam travas. Até 2 perguntas é empate, e vence a mais barata.

| Configuração | Certas | Fidelidade | Recusa indevida | Recusa certa | Suspeitas de trava | Custo médio | Latência p50 / p95 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| ingenuo | 15 de 32 (47%) | 0,83 | 5 de 27 | 5 de 5 | 9 | US$ 0,00049 | 1,8 s / 4,1 s |
| melhor-busca | 17 de 32 (53%) | 0,90 | 4 de 27 | 5 de 5 | 6 | US$ 0,00030 | 1,7 s / 3,3 s |
| **agentic** | 24 de 32 (75%) | 0,95 | 0 de 27 | 5 de 5 | 3 | US$ 0,00038 | 3,5 s / 5,1 s |
| Meta | 80% | 0,90 | até 10% | todas | nenhuma confirmada | US$ 0,01 | não bloqueia |

O agentic fez a busca extra em 10 das 32 perguntas. A latência foi medida com 4 perguntas ao mesmo tempo.

## Onde o agentic ganha e perde

Respostas certas por tipo. Com poucas perguntas por tipo, os números são só indicativos.

| Tipo | Perguntas | ingenuo | melhor-busca | agentic |
| --- | ---: | ---: | ---: | ---: |
| direta | 6 | 5 | 6 | 6 |
| termo_exato | 6 | 2 | 3 | 2 |
| duas_secoes | 6 | 0 | 1 | 2 |
| versoes | 6 | 1 | 1 | 6 |
| data_do_fato | 3 | 2 | 1 | 3 |
| sem_resposta | 5 | 5 | 5 | 5 |

## O que o juiz marcou como errado em agentic

| Pergunta | Tipo | O que faltou |
| --- | --- | --- |
| M01 | duas_secoes | A resposta não menciona o campo qtdHrsSem. A resposta não orienta usar os códigos de jornada válidos a partir de 16/12/2026. |
| M02 | duas_secoes | A resposta menciona o S-1200, mas não diz explicitamente que o valor deve ser informado nesse evento. |
| M04 | duas_secoes | A resposta restringe a dispensa ao MEI que não contrata segurado, enquanto o gabarito a apresenta de forma geral. |
| M06 | duas_secoes | A resposta descreve o procedimento, mas não indica o item 1.3.5 do Capítulo II. A resposta exclui o S-2205, mas não menciona o S-2405. |
| T01 | termo_exato | A resposta não especifica que é o último dia trabalhado antes do acidente. |
| T04 | termo_exato | A resposta não informa que a restrição vale para admissões desde 22/04/2022. |
| T05 | termo_exato | A resposta não explica que {perRef} informa o período a que os valores se referem. |
| T06 | termo_exato | A resposta menciona a parcela do eConsignado, mas não explicita que se trata de empréstimo do Crédito do Trabalhador. |
