# Etapa 1 — Expectativas para o assistente de documentação

Entrevista com Igor em 21/12/2026. Etapa aprovada por Igor.

## O que o portfólio deve demonstrar

O leitor principal é o tech lead que avalia candidatos a AI Engineer ou Forward Deployed Engineer no Brasil. O README bilíngue (PT-BR e inglês) abre com o diagnóstico da busca e a matriz de comparação, com um resumo que um recrutador entende em um minuto.

**Pergunta central:** quando o assistente erra, a culpa é da busca ou da resposta? E quais técnicas de busca melhoram o resultado o suficiente para justificar o custo e a latência?

Os outros cases compararam agente contra chamada única, estágios de maturidade e técnicas de prompt. Este compara estratégias de busca e mede busca e resposta separadamente.

## Documentação: Manual de Orientação do eSocial (MOS S-1.3)

É o manual oficial que explica às empresas como enviar dados trabalhistas ao governo. O problema é real: o manual passa de 400 páginas e muda várias vezes por ano.

| Consolidação | Publicada em | Páginas |
| --- | --- | ---: |
| [Até a NO 05.2025](https://www.gov.br/esocial/pt-br/documentacao-tecnica/manuais/mos-s-1-3-consolidada-ate-a-no-s-1-3-05-2025-com-marcacoes.pdf) | 29/08/2025 | 405 |
| [Até a NO 13.2026](https://www.gov.br/esocial/pt-br/documentacao-tecnica/manuais/mos-s-1-3-consolidada-ate-a-no-s-1-3-13-2026.pdf) | 02/12/2026 | 435 |

NO é a Nota Orientativa, que lista os itens alterados em relação à consolidação anterior. As notas de 01.2024 a 13.2026 estão no [índice oficial](https://www.gov.br/esocial/pt-br/documentacao-tecnica).

**Por que serve ao case**

- **Versões quase iguais.** É fácil trazer o trecho certo da versão errada.
- **Códigos exatos.** Eventos (`S-2200`) e campos (`{tpJornada}`) testam se o BM25 ajuda a busca vetorial.
- **Gabarito com apoio oficial.** As notas dizem quais itens mudaram. Cada uma cobre só um passo, então comparar as duas versões acima exige percorrer as notas 06 a 13.

**Pontos de atenção**

- **Parsing.** Os dois PDFs têm texto extraível na amostra de páginas testada, mas não têm marcadores de seção. Os títulos precisam ser reconhecidos no texto para a citação funcionar. É o candidato à prova de risco.
- **Versões.** Ainda falta confirmar na Etapa 4 se ficam estas duas. A de 2025 foi baixada na edição "com marcações", que destaca mudanças em verde.
- **Licença.** O site do eSocial usa [CC BY-ND 3.0](https://creativecommons.org/licenses/by-nd/3.0/deed.pt-br), que não permite distribuir versões modificadas. Conduta proposta: baixar os PDFs do gov.br na instalação, não incluir no repositório os PDFs nem o texto processado e exibir só trechos literais curtos, com fonte. O art. 8º, IV, da [Lei 9.610/98](https://www2.camara.leg.br/legin/fed/lei/1998/lei-9610-19-fevereiro-1998-365399-normaatualizada-pl.html) exclui atos oficiais da proteção autoral, mas não sei se isso alcança o manual. Por isso, sigo a regra mais restritiva.
- **Escopo.** O assistente localiza e cita o manual. Não dá orientação trabalhista ou jurídica.

Alternativas avaliadas: manuais do Pix, Python em PT-BR, Kubernetes, PostgreSQL e Django.

## O que o assistente precisa responder

| Tipo | O que testa |
| --- | --- |
| Direta | Achar o item certo |
| Termo exato | Códigos de evento e nomes de campo |
| Duas seções | Juntar partes distantes do manual |
| Diferença entre versões | Separar e comparar consolidações |
| Sem resposta no manual | Dizer que não encontrou |

Toda resposta cita arquivo, seção, versão e link. Perguntas vagas ou leigas ficam fora da medição nesta versão.

## Como a pessoa vai experimentar

CLI, API e página web, todas sobre o mesmo núcleo. A página mostra a resposta com citações e, ao lado, os trechos que cada etapa da busca trouxe e em que posição. Ela é a última parte a ser construída.

## Como decidir se está pronto

- **Metas separadas** para a busca e para a resposta, com números definidos na Etapa 4, antes do código.
- **Travas:** inventar resposta, citar um trecho que não sustenta o texto ou usar a versão errada bloqueia a publicação, mesmo com média alta. A Etapa 4 define como medir cada uma.
- **Gabarito** escrito antes da primeira execução, com casos guardados até o fim.
- **Custo médio de até US$ 0,01 por pergunta**, somando reescrita, busca, reranking e resposta. É um orçamento, não um resultado medido.

## Prazo

Meta: publicar entre **22 e 23/12/2026**. Horas disponíveis de Igor: não informadas.

Confiança no case completo nesse prazo: **baixa**. A escrita do código não é o gargalo. O que pesa são as aprovações, a revisão do gabarito, os roteiros de teste, os merges e as rodadas de evals. O contract-extractor também tem meta para 22/12.

Se o tempo apertar, proponho cortar nesta ordem:

1. Pergunta ao vivo na demo pública, mantendo as execuções gravadas.
2. Acabamento da página web, mantendo a visão de diagnóstico.
3. Deploy público, mantendo o `docker compose up`.
4. Cross-encoder grande, trocado por um menor e mais rápido.
5. Quantidade de perguntas do gabarito, mantendo todos os tipos e casos guardados.

Ordem revista na Etapa 3, quando um teste mostrou que o late interaction é o reranker mais rápido na consulta.

**Não entram no corte:** gabarito antes da execução, medição separada de busca e resposta, travas e a matriz de comparação.
