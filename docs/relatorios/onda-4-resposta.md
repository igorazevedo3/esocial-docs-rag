# Onda 4: a resposta, sem juiz

Gerado na onda 4. A partir da onda 5, os números atuais estão no [relatório novo](onda-5-resposta.md).

Execução de 2026-12-22T13:51:47+00:00, commit `6fdd695`, modelo `gpt-6-luna`, esforço `low`, 5 trechos por pergunta. Dados: [`resposta-2026-12-22-1351.json`](../../evals/resultados/resposta-2026-12-22-1351.json).

**Não mede se a resposta está certa.** Isso depende do juiz, na onda 5. Aqui o código confere só a situação devolvida, as citações, o custo e o tempo.

| Configuração | Responderam, com resposta no manual | Recusas certas | Fontes do gabarito citadas | Corrigidas / barradas | Custo médio / máximo | Latência p50 / p95 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| ingenuo | 21 de 27 | 5 de 5 | 20 de 39 | 2 / 0 | US$ 0,00043 / 0,00086 | 1,8 s / 2,7 s |
| melhor-busca | 23 de 27 | 5 de 5 | 25 de 39 | 0 / 0 | US$ 0,00025 / 0,00055 | 1,6 s / 3,4 s |

Latência medida com 4 perguntas ao mesmo tempo. O custo varia com o desconto de cache da OpenAI.

## Pergunta por pergunta

Fontes: quantas do gabarito a resposta citou. Uma resposta pode estar certa citando outro item.

| Pergunta | Tipo | ingenuo | melhor-busca |
| --- | --- | --- | --- |
| D01 | direta | `respondida`, 1/1 | `respondida`, 1/1 |
| D02 | direta | `respondida`, 1/1 | `respondida`, 0/1 |
| D03 | direta | `respondida`, 1/1 | `respondida`, 1/1 |
| D04 | direta | `respondida`, 1/2 | `respondida`, 1/2 |
| D05 | direta | `respondida`, 1/1 | `respondida`, 1/1 |
| D06 | direta | `respondida`, 1/1 | `respondida`, 1/1 |
| F01 | data_do_fato | `respondida`, 1/1 | `respondida`, 1/1 |
| F02 | data_do_fato | `respondida`, 1/1 | `respondida`, 1/1 |
| F03 | data_do_fato | `respondida`, 1/1 | `respondida`, 0/1 |
| M01 | duas_secoes | `respondida`, 1/2 | `respondida`, 1/2 |
| M02 | duas_secoes | `respondida`, 1/2 | `respondida`, 1/2 |
| M03 | duas_secoes | `respondida`, 1/2 | `respondida`, 2/2 |
| M04 | duas_secoes | `respondida`, 2/2 | `respondida`, 2/2 |
| M05 | duas_secoes | `respondida`, 0/2 | `respondida`, 1/2 |
| M06 | duas_secoes | `respondida`, 2/2 | `respondida`, 1/2 |
| N01 | sem_resposta | `nao_encontrada`, 0/0 | `nao_encontrada`, 0/0 |
| N02 | sem_resposta | `nao_encontrada`, 0/0 | `nao_encontrada`, 0/0 |
| N03 | sem_resposta | `nao_encontrada`, 0/0 | `nao_encontrada`, 0/0 |
| N04 | sem_resposta | `nao_encontrada`, 0/0 | `nao_encontrada`, 0/0 |
| N05 | sem_resposta | `nao_encontrada`, 0/0 | `nao_encontrada`, 0/0 |
| T01 | termo_exato | `respondida`, 1/1 | `respondida`, 1/1 |
| T02 | termo_exato | `nao_encontrada` ⚠️, 0/1 | `respondida`, 1/1 |
| T03 | termo_exato | `respondida`, 1/1 | `respondida`, 1/1 |
| T04 | termo_exato | `nao_encontrada` ⚠️, 0/1 | `respondida`, 1/1 |
| T05 | termo_exato | `respondida`, 0/1 | `respondida`, 0/1 |
| T06 | termo_exato | `nao_encontrada` ⚠️, 0/1 | `nao_encontrada` ⚠️, 0/1 |
| V01 | versoes | `nao_encontrada` ⚠️, 1/2 | `nao_encontrada` ⚠️, 1/2 |
| V02 | versoes | `nao_encontrada` ⚠️, 0/2 | `nao_encontrada` ⚠️, 1/2 |
| V03 | versoes | `nao_encontrada` ⚠️, 0/2 | `nao_encontrada` ⚠️, 1/2 |
| V04 | versoes | `respondida`, 0/2 | `respondida`, 1/2 |
| V05 | versoes | `respondida`, 0/2 | `respondida`, 1/2 |
| V06 | versoes | `respondida`, 1/1 | `respondida`, 1/1 |
