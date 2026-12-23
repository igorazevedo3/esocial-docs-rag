# Plano em ondas

21/12/2026. Aprovado por Igor. Uma onda por vez, cada uma em uma branch e uma PR. Igor faz o merge.

## Regras de toda onda

1. Critérios de aceite escritos na PR antes do código.
2. Testes primeiro, depois o código mínimo.
3. `./scripts/verify.sh` e CI passando: lint, tipos e testes, sem chamar o LLM.
4. A PR explica cada parte em linguagem simples e traz um roteiro de teste manual.
5. Decisões e erros vão para `docs/decisoes.md`.
6. A próxima onda só começa depois do merge e do seu sinal.

## Visão geral

```mermaid
flowchart LR
    o1[1. Prova de risco<br/>ler o PDF] --> o2[2. Índice e<br/>busca]
    o2 --> o3[3. Medir a<br/>busca]
    o3 --> o4[4. Resposta<br/>com citação]
    o4 --> o5[5. Agentic e<br/>medir a resposta]
    o5 --> o6[6. API e<br/>página]
    o6 --> o7[7. Lançamento]
    o7 -.-> o8[8. Ao vivo]
    o8 --> o9[9. Página do case<br/>e chave]
```

| Onda | Branch | Sua parte |
| --- | --- | --- |
| 1 | `onda/1-leitura` | Conferir 10 itens contra o PDF |
| 2 | `onda/2-busca` | Fazer buscas no terminal |
| 3 | `onda/3-evals-busca` | Ler a matriz e escolher a busca |
| 4 | `onda/4-resposta` | Fazer perguntas e abrir os links |
| 5 | `onda/5-agentic` | Conferir 15 notas do juiz |
| 6 | `onda/6-pagina` | Usar a página e rodar o Docker |
| 7 | `onda/7-lancamento` | Entregar as reservadas, confirmar travas, publicar |
| 8 | `onda/8-ao-vivo` | Configurar Supabase e limite de gasto |
| 9 | `onda/9-lp-chave` | Testar com uma chave de verdade |

## Onda 1: prova de risco

**Dúvida a resolver:** dá para reconhecer seção, bloco e item no PDF com qualidade suficiente para citar?

**Entrega:** coleta dos PDFs com conferência de hash, leitura com pdfplumber, limpeza e lista de itens com etiquetas. Inclui o teste do gabarito e a estrutura inicial do repositório com CI.

**Aceite**

- [x] Todos os eventos do sumário são encontrados nas duas versões.
- [x] Os dois blocos do `S-2500` ficam separados.
- [x] As frases do gabarito de desenvolvimento caem no item e na página indicados: 100%.
- [x] Em 30 itens sorteados, pelo menos 28 têm início, fim e seção corretos.
- [x] Frases que atravessam páginas saem inteiras, sem o número da página no meio.
- [x] As tabelas são listadas, e o relatório diz como cada uma foi tratada.

**Se falhar:** testar o Docling por no máximo uma rodada. Se também falhar, citar seção e página, sem o item, e rever a especificação com você antes de seguir.

## Onda 2: índice e busca

**Entrega:** os dois chunkings, Postgres com pgvector, BM25, fusão RRF e um comando que mostra a posição de cada trecho em cada etapa.

**Aceite**

- [x] Indexar duas vezes não duplica trechos.
- [x] Filtro por versão nunca devolve trecho da outra.
- [x] Buscar `{qtdHrsSem}` e `S-2206` pelo BM25 traz trechos com esses termos.
- [x] A fusão reproduz o exemplo do [desenho](02-desenho.md).
- [x] `docker compose up` sobe o banco e indexa com uma chave.

## Onda 3: medir a busca

**Entrega:** recall@k e MRR, os dois rerankers, a escolha entre os embeddings `small` e `large` e a matriz de 10 linhas.

**Aceite**

- [x] As métricas têm testes com resultados calculados à mão.
- [x] Cada linha traz qualidade, latência e custo, com data e configuração.
- [x] Cada fonte perdida aponta a etapa culpada: leitura, busca ou ordenação.
- [x] Os tempos dos rerankers são medidos um por vez.

**Espera prevista:** o mLateOn pode levar até 46 minutos para indexar tudo nesta máquina. Acontece uma vez, e o resultado fica guardado.

## Onda 4: resposta com citação

**Entrega:** o fluxo no LangGraph com os finalistas ingênuo e reranker, a conferência de citações, a recusa e o Langfuse opcional.

**Aceite**

- [x] Citação com frase inexistente é barrada em teste.
- [x] Versão fora da base devolve `versao_nao_coberta`.
- [x] Falha do LLM vira mensagem clara, sem resposta pela metade.
- [x] Custo e tokens ficam registrados por pergunta.

## Onda 5: agentic e medir a resposta

**Entrega:** a decisão de buscar de novo, uma busca por versão nas comparações, o Ragas, o juiz e a comparação dos três finalistas.

**Aceite**

- [x] Nunca há mais de uma busca extra, e um teste garante isso.
- [x] Você conferiu 15 notas do juiz, com pelo menos 13 concordâncias.
- [x] A vencedora sai da regra escrita na especificação.
- [x] O relatório mostra em quais tipos de pergunta o agentic ganha e perde.

## Onda 5b: citação que sustenta a afirmação

Fora do plano original. Corrige a trava de citação confirmada na onda 5.

**Aceite**

- [x] O que não se sustenta é corrigido uma vez ou cortado, com teste.
- [x] As suspeitas caem nas duas rodadas, sem perder mais de 2 respostas certas em nenhuma.
- [x] Você conferiu a suspeita que sobrou na rodada publicada: confirmada, então a trava segue aberta.

## Onda 6: API e página

**Entrega:** FastAPI, página em Streamlit com diagnóstico, execuções gravadas e Docker completo. **Você aprova um protótipo antes do código da página**, lição do Metric Investigator.

**Aceite**

- [x] CLI, API e página dão a mesma resposta para a mesma execução gravada.
- [x] O diagnóstico mostra a posição em cada etapa.
- [x] Um clone limpo funciona seguindo só o README.

## Onda 6b: as palavras do dia a dia

Fora do plano original. Mede perguntas com as palavras do RH e refaz a conta da trava de citação.

**Aceite**

- [x] Dez perguntas do dia a dia, com fonte conferida no manual e arquivo congelado.
- [x] Correção medida ao lado da versão atual. Não cumpriu a regra e não foi adotada.
- [x] Você conferiu as suspeitas e definiu a nova regra da trava.

## Onda 6c: a busca

Fora do plano original. Atinge a meta da busca e melhora as perguntas do dia a dia antes do lançamento.

**Aceite**

- [x] recall@5 de 0,85 e MRR de 0,70 nas perguntas de desenvolvimento.
- [x] A versão nova passa na regra escrita antes, em duas rodadas.
- [x] Você conferiu as suspeitas: nenhuma grave.

## Onda 7: lançamento

**Entrega:** rodada reservada, README em PT-BR e inglês, licença, página pública com execuções gravadas.

**Aceite**

- [x] Configuração congelada em commit antes da rodada reservada.
- [ ] Metas e travas atendidas. **Não foram:** três metas ficaram abaixo e a trava de citação foi acionada. O projeto sai como estudo de caso.
- [x] Todo número do README aponta para um resultado salvo.
- [x] Fonte, licença do manual e autoria com IA declaradas.

## Onda 7b: não supor o que a pessoa não disse

Fora do plano original. Tenta corrigir o erro que bloqueou o lançamento, antes da pergunta ao vivo.

**Aceite**

- [x] Seis perguntas novas em que falta dizer o caso, com fonte conferida.
- [x] Correção medida com a regra escrita antes. Não passou e não foi adotada.

## Onda 8: pergunta ao vivo

Confirmada por Igor em 22/12/2026: quem não é técnico precisa fazer a própria pergunta. Deixou de ser a primeira da lista de cortes. Entraria só depois do lançamento. Como a prova final reprovou, Igor decidiu abri-la como versão de teste, com aviso na tela.

**Aceite**

- [x] Limite de 5 perguntas por visitante e 50 no total, por dia, com teste.
- [x] Limite rígido de gasto ligado na OpenAI.
- [x] Com o banco fora do ar, as execuções gravadas continuam abrindo.

## Onda 9: página do case e chave do visitante

Pedida por Igor em 23/12/2026, com o mesmo modelo do Metric Investigator.

**Aceite**

- [x] O endereço principal abre na página do case, em português e inglês, e a demo abre em `/demo`.
- [x] A cota grátis segue igual. Quando acaba, a tela oferece a chave do visitante, que não ocupa a cota.
- [x] A chave não é gravada em banco, log ou Langfuse, com teste.
- [x] Uma pergunta iniciada com a chave do visitante nunca usa a da página.
- [x] Cores, fontes, logo e assinatura seguem a IAMV.
- [x] `./scripts/verify.sh` passa.

## Prazo

| Dia | Ondas | O que decide o ritmo |
| --- | --- | --- |
| 22/12 | 1 a 4 | Sua revisão, seus merges e a indexação do mLateOn |
| 23/12 | 5 a 7 | Conferência do juiz, protótipo da página e rodada reservada |
| Depois | 8 | Contas externas |

**Confiança: baixa.** O plano supõe que você responda a cada PR em pouco tempo, nos dois dias em que o contract-extractor também fecha. Uma trava acionada na onda 7 já estoura a data. Nesse caso, o prazo cede, e as travas ficam.
