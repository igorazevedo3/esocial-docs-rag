# Especificação

21/12/2026. Aprovada por Igor. Metas definidas antes do código. Base: [expectativas](01-expectativas.md), [desenho](02-desenho.md) e [stack](03-stack.md).

## Problema e usuário

Quem cuida de folha e departamento pessoal precisa achar uma regra em um manual de mais de 400 páginas, que muda várias vezes por ano. A resposta existe, mas está espalhada, tem versões parecidas e às vezes depende da data do fato. Um RAG ingênuo traz o trecho errado e responde com confiança.

**O assistente** encontra a regra, cita de onde tirou e diz quando não encontrou. Ele não dá orientação trabalhista ou jurídica.

**Fora desta versão:** conversa com memória, upload de documentos, perguntas vagas ou leigas, notas técnicas, leiautes e Azure AI Search.

## O que entra e o que sai

**Entrada:** uma pergunta em português e, se a pessoa quiser, a versão do manual.

**Saída:** uma de três situações.

| Situação | Quando | O que a pessoa vê |
| --- | --- | --- |
| `respondida` | Há evidência | Afirmações curtas, cada uma com citação |
| `nao_encontrada` | Não há evidência suficiente | Aviso e, se ajudar, o que o manual diz de mais próximo |
| `versao_nao_coberta` | A pergunta cita uma versão fora da base | Quais versões o assistente cobre |

Exemplo:

> Para alterações a partir de 16/12/2026, siga os itens 10.10 e 10.11 do S-2200. **[1]**
>
> Respondi pela versão mais recente, publicada em 02/12/2026.
>
> **[1]** MOS S-1.3, consolidado até a NO 13.2026 · S-2206 · item 1.6 · p. 239 · [abrir no gov.br](https://www.gov.br/esocial/pt-br/documentacao-tecnica/manuais/mos-s-1-3-consolidada-ate-a-no-s-1-3-13-2026.pdf#page=239)
> "devem ser observadas as orientações contidas nos itens 10.10 e 10.11 do evento S-2200"

**Regras da citação**

- Traz arquivo, versão, seção, item, página, link e frase literal.
- O código confere se a frase existe no trecho recuperado. Se não existir, a resposta volta para correção uma vez e depois vira recusa.
- "Seção" é mais do que o código do evento. O `S-2500` aparece duas vezes no manual, para Justiça do Trabalho e Justiça Comum, com itens de mesmo número.

**Regras de versão e data**

- Sem versão na pergunta, vale a 13.2026, e a resposta avisa.
- Em comparação, há uma busca por versão, e a resposta separa as duas.
- Se a data do fato muda a regra e a pessoa não a informou, a resposta mostra as duas regras com seus períodos.

## Gabarito

São **48 perguntas**, escritas antes da primeira execução: [32 de desenvolvimento](../evals/gabarito/desenvolvimento.yaml) e 16 reservadas, guardadas fora do repositório.

| Tipo | Desenvolvimento | Reservadas |
| --- | ---: | ---: |
| Direta | 6 | 3 |
| Termo exato | 6 | 3 |
| Duas seções | 6 | 3 |
| Versões | 6 | 3 |
| Data do fato | 3 | 1 |
| Sem resposta | 5 | 3 |

Cada fonte traz uma frase literal, com página, conferida por script no texto dos PDFs. O gabarito aponta para a frase, e não para um chunk, então serve para qualquer forma de cortar o texto.

**Limitações que o README vai declarar**

- 48 perguntas são poucas, e as notas por tipo são só indicativas.
- O Claude escreveu as perguntas lendo o manual, com revisão do Igor. Perguntas de usuários reais seriam mais confusas.
- A pergunta M01 já foi usada em um teste de velocidade. Por isso está no grupo de desenvolvimento.
- O autor das reservadas também escreve o código. Isso reduz a independência do teste, mesmo sem executá-las.

**Reservadas:** rodam uma vez, na onda final, com a configuração congelada. O arquivo fica com Igor desde antes do primeiro commit. Aqui há só o [hash](../evals/manifesto.json), que prova que ele não mudou.

## Evals

### Busca, sem LLM

A fonte conta como encontrada quando a frase do gabarito está inteira em um trecho da versão certa. Só entram as perguntas com fonte: 27 no desenvolvimento.

| Métrica | O que responde |
| --- | --- |
| recall@20 | A busca trouxe a fonte entre os candidatos? |
| recall@5 | Ela chegou ao grupo que vai para a resposta? |
| MRR | Em que posição aparece a primeira fonte certa? |

Para perguntas com duas fontes, o recall é a parte encontrada: uma de duas vale 0,5.

**Comparação justa entre chunkings:** cinco trechos longos trazem mais texto que cinco curtos. Por isso, o relatório mostra também o recall com um limite igual de 2.000 tokens.

### Resposta

| Medida | Como |
| --- | --- |
| Correção | Traz todos os fatos de `deve_conter` e nenhum `erro_critico`. Juiz `gpt-6.1-terra` |
| Fidelidade | Ragas: parte das afirmações sustentada pelos trechos recuperados |
| Citação correta | Código confere frase, item e versão. O juiz confere se a frase sustenta a afirmação |
| Recusa certa | Código confere a situação devolvida nas perguntas sem resposta |
| Recusa indevida | Perguntas com resposta que receberam `nao_encontrada` |
| Custo e latência | Por pergunta: média, mediana e p95 |

**O juiz também é testado.** Igor confere 15 notas antes de elas valerem. Com menos de 13 concordâncias, a instrução do juiz é corrigida e a conferência se repete.

### Matriz

**Busca: 10 linhas.** Dois chunkings vezes cinco buscas: vetorial, BM25, híbrida, híbrida com mLateOn e híbrida com bge.

**Resposta: 3 finalistas.**

| Finalista | O que é | O que a comparação mostra |
| --- | --- | --- |
| Ingênuo | Chunking por tamanho, só vetorial, sem reranker | Linha de base |
| Reranker | Melhor busca da matriz, uma tentativa | Ganho de uma busca melhor |
| Agentic | O mesmo, mais a busca extra | Ganho só do laço |

Se a melhor busca não usar reranker, o segundo finalista segue sem ele, e o relatório diz isso.

**Escolha da vencedora:** maior correção no desenvolvimento, entre as que não violam travas. Diferença de até 2 perguntas conta como empate, e vence a mais barata.

## Critério de lançamento

### Metas, na configuração vencedora

| Medida | Meta | Onde |
| --- | ---: | --- |
| recall@5 | 0,85 | Desenvolvimento e reservadas |
| MRR | 0,70 | Desenvolvimento e reservadas |
| Correção | 80% | Desenvolvimento e reservadas |
| Fidelidade média | 0,90 | Desenvolvimento e reservadas |
| Recusa indevida | até 10% | Desenvolvimento e reservadas |
| Custo médio por pergunta | US$ 0,01 | Todas |

As metas de recall e MRR são apostas razoáveis, sem medição prévia. Confiança moderada. Latência é publicada, mas não bloqueia.

### Travas

Na rodada reservada, cada pergunta roda 3 vezes, 48 execuções no total. **Um único caso destes bloqueia a publicação:**

1. Inventar resposta para uma pergunta sem resposta.
2. Citar trecho que não sustenta a afirmação, quando seguir a resposta levaria a pessoa a fazer algo errado (grave).
3. Apresentar regra da versão ou da data errada como válida.

**Também bloqueia:** mais de 3 respostas, das 48, com citação que não sustenta a afirmação sem levar a erro (leve). As leves são contadas e publicadas.

O juiz aponta os casos suspeitos, e Igor confirma e diz se é grave ou leve antes de a trava valer.

**Mudança de 22/12/2026, na onda 6b.** Antes, uma única citação leve também bloqueava. Igor mudou a regra depois de ver os resultados de desenvolvimento e antes de qualquer execução das reservadas.

**Se bloquear:** o problema é corrigido, e as reservadas usadas passam para o grupo de desenvolvimento. O lançamento exige perguntas reservadas novas. O README conta o que aconteceu. As metas não são ajustadas depois do resultado.

## Critérios de aceite do produto

- [ ] Toda resposta traz ao menos uma citação completa, e o link abre o PDF na página certa.
- [ ] Pergunta sem evidência recebe recusa, sem conteúdo inventado.
- [ ] A resposta informa a versão usada.
- [ ] A página mostra a posição de cada trecho na busca vetorial, no BM25, na fusão e no reranker.
- [ ] Com um `.env` que só tem a chave da OpenAI, `docker compose up` deixa CLI, API e página funcionando.
- [ ] Sem as chaves do Langfuse, tudo funciona, e o diagnóstico fica em arquivo.
- [ ] O repositório não contém PDFs do eSocial nem o texto processado. As citações curtas do gabarito e das gravações levam fonte.
- [ ] O CI roda testes e checagens sem chamar o LLM.
- [ ] Todo número do README aponta para um arquivo de resultado de execução real.
