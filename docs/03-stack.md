# Etapa 3 — Tecnologias e ferramentas

21/12/2026. Etapa aprovada por Igor. Versões, preços e limites conferidos hoje nas fontes oficiais. "Medi" indica teste nesta máquina.

## Resumo

| Decisão | Recomendo | Confiança |
| --- | --- | --- |
| Orquestração | LangGraph 1.3 | Alta |
| Leitor de PDF | pdfplumber 0.11 | Alta |
| Banco vetorial | Postgres com pgvector 1.0 (escolha de Igor) | Alta |
| BM25 | `bm25s` 0.3 em português, dentro da aplicação | Alta |
| Fusão | RRF em código próprio, com `k = 60` | Alta |
| Embeddings | `text-embedding-3-small`, desafiado pelo `3-large` | Moderada |
| Reranker 1 | `mLateOn` (late interaction) | Moderada |
| Reranker 2 | `bge-reranker-v2-m3` int8 (cross-encoder) | Moderada |
| LLM | `gpt-6-luna` | Alta no custo, moderada na qualidade |
| Juiz dos evals | `gpt-6.1-terra` | Moderada |
| Tracing | Langfuse Cloud, opcional no clone | Alta |
| Evals | Código próprio para a busca, Ragas 0.4 para a resposta | Alta |
| Demo | FastAPI, CLI e Streamlit | Alta |
| Deploy | Streamlit Community Cloud e Supabase: exemplos gravados e pergunta ao vivo com limite diário (escolha de Igor) | Moderada |
| Azure AI Search | Depois da publicação | Alta |

Quem clona precisa de **uma chave**, a da OpenAI. Python 3.12 com `uv`, como nos outros cases.

## O teste que mudou minha recomendação

Reordenei 20 trechos reais do manual para uma pergunta, em CPU de 4 núcleos e sem GPU:

| Modelo | Tipo | Tempo por pergunta | Licença |
| --- | --- | ---: | --- |
| [mLateOn](https://huggingface.co/lightonai/mLateOn) | Late interaction | **cerca de 0,1 s** | Apache 2.0 |
| [mMiniLM](https://huggingface.co/cross-encoder/mmarco-mMiniLMv2-L12-H384-v1) | Cross-encoder pequeno | 4,0 s | Apache 2.0 |
| [bge-reranker-v2-m3 int8](https://huggingface.co/BAAI/bge-reranker-v2-m3) | Cross-encoder grande | 11,4 s | Apache 2.0 |

É a diferença entre a entrevista completa e a ficha já preenchida: o late interaction faz o trabalho pesado na indexação.

**Leia com cuidado:** a máquina rodava outros programas. Numa primeira medição, com outros modelos carregados, o mLateOn marcou 2,3 s. Repeti isolado e deu 0,1 s. Os tempos serão medidos de novo nos evals. É um teste de velocidade: uma pergunta não prova qualidade.

**O preço do mLateOn** aparece antes da pergunta: download de cerca de 1,25 GB e indexação lenta, de 1,9 trecho por segundo na amostra. A versão nova tem cerca de 1.300 itens, então são até 12 minutos por versão e por tipo de chunking.

**Consequência:** na Etapa 1, propus cortar o late interaction se o prazo apertasse. Retiro essa proposta. Se for preciso cortar, a troca é o `bge` pelo mMiniLM. A execução ao vivo entra por último e passa a ser o primeiro corte.

## Decisão por decisão

### Orquestração: LangGraph

| Opção | A favor | Contra |
| --- | --- | --- |
| **LangGraph** | O desenho já é um grafo com laço. Você já o usou em dois cases. Integra com o Langfuse | Mais uma camada para depurar |
| Python puro | Mínimo de dependências | Reescrever estado, laço e rastreamento |
| LlamaIndex | Muitas peças de RAG prontas | Esconde justamente as etapas que o case quer medir |

### Leitor de PDF: pdfplumber

| Opção | A favor | Contra |
| --- | --- | --- |
| **pdfplumber** | Informa a fonte de cada letra. Os números dos itens saem em negrito, o que ajuda a separar título de citação no texto. Medi 30 páginas em 3,4 s | Exige regras próprias |
| pypdf | Mais simples, já usado no contract-extractor | Só com o texto, "S-2200" no início da linha pode ser título ou frase quebrada |
| Docling | Detecta estrutura com modelos | Mais pesado, e o manual tem um padrão claro |
| PyMuPDF | Muito rápido | Licença AGPL ou comercial |

Nas 30 páginas testadas não havia tabelas. O manual tem algumas, e elas entram na prova de risco.

### Banco vetorial: Postgres com pgvector

| Opção | A favor | Contra |
| --- | --- | --- |
| **pgvector** (escolhido) | Postgres é comum em empresas, e você já o conhece. O Supabase hospeda a demo com o mesmo banco | Aparece no case de atendimento. Não faz BM25 nem late interaction pronto |
| Qdrant | Faz os três tipos de busca no mesmo lugar. Era a minha recomendação | Um serviço novo para hospedar e aprender |
| Arquivos locais | Sem serviço nenhum | Menos próximo de um ambiente real |

O banco guarda os trechos, as etiquetas e os vetores. O que ele não faz, resolvemos assim:

- **Busca exata, sem índice aproximado.** São poucos milhares de trechos. Comparar com todos evita que um índice aproximado perca o trecho certo e confunda o diagnóstico.
- **Late interaction em dois passos.** A busca comum traz 20 candidatos, e o Python compara os vetores do mLateOn só nesses 20. Medi essa conta em cerca de 0,01 s.

O diferencial deste case passa a ser a medição da busca, e não o banco. O README deve deixar isso claro, já que o pgvector se repete.

### BM25 e fusão

| Opção | A favor | Contra |
| --- | --- | --- |
| **[bm25s](https://github.com/xhluca/bm25s)** | Funciona igual no clone e na demo. Medi 0,11 s para indexar uma versão do manual e 1,7 ms por busca | O índice vive na memória da aplicação |
| [pg_textsearch](https://github.com/timescale/pg_textsearch) | BM25 dentro do Postgres, com licença aberta | Não aparece na [lista de extensões do Supabase](https://supabase.com/docs/guides/database/extensions), então a demo usaria outra busca |
| ParadeDB | BM25 completo no Postgres | Licença AGPL e outra imagem de banco |
| Busca textual nativa do Postgres | Já vem instalada | Não é BM25 |

O índice do `bm25s` é recriado a partir do banco quando a aplicação inicia. Assim, o Postgres continua sendo a única fonte dos trechos e não há dois índices para sincronizar.

Um cuidado: no radicalizador de português testado, `demissão` e `demissões` viram `demissã` e `demissõ`, que **não casam entre si**. A busca vetorial precisa cobrir esses casos.

A fusão RRF fica em código próprio, porque o diagnóstico precisa da posição em cada lista. São poucas linhas.

### Embeddings: `text-embedding-3-small`

| Opção | US$ por milhão de tokens | A favor | Contra |
| --- | ---: | --- | --- |
| **[3-small](https://developers.openai.com/api/docs/models/text-embedding-3-small)** | 0,02 | Indexa rápido, com a mesma chave | Qualidade em PT-BR a medir |
| [3-large](https://developers.openai.com/api/docs/models/text-embedding-3-large) | 0,13 | Candidato mais forte, com a mesma chave | 6,5 vezes o preço |
| [bge-m3](https://huggingface.co/BAAI/bge-m3) | local | Multilíngue, licença MIT | Pesado para indexar sem GPU |
| [Qwen3-Embedding-0.6B](https://huggingface.co/Qwen/Qwen3-Embedding-0.6B) | local | Multilíngue, Apache 2.0 | Também pesado sem GPU |

As duas versões somam cerca de 2 milhões de letras, algo perto de 600 mil tokens. Indexar tudo custa centavos nos dois modelos da OpenAI. **Na onda 6c, o padrão passou a ser o `3-large`:** com o corte por item, ele atinge as duas metas da busca.

Comparo os dois só nos casos de desenvolvimento e sigo com o vencedor, para não dobrar a matriz.

### Rerankers

Entram os dois do teste, mais a opção "sem reranker". Descartei o [jina-colbert-v2](https://huggingface.co/jinaai/jina-colbert-v2) e os rerankers da Jina porque a licença proíbe uso comercial. Rerankers por API, como o da Cohere, pedem uma segunda chave.

### LLM e juiz

| Modelo | Entrada / saída, US$ por milhão | Papel |
| --- | ---: | --- |
| **[gpt-6-luna](https://developers.openai.com/api/docs/models/gpt-6-luna)** | 0,10 / 0,50 | Reescreve, decide se basta e responde |
| [Claude Haiku 5.5](https://platform.claude.com/docs/en/models/haiku-5-5/overview) | 0,10 / 0,50 | Mesmo preço. Exige outra chave |
| gpt-5.4-mini | 0,75 / 4,50 | Usado no contract-extractor, mais caro |
| **gpt-6.1-terra** | 1,00 / 5,00 | Só o juiz dos evals |

O juiz é diferente do modelo avaliado para reduzir o risco de um modelo aprovar o próprio estilo. Antes de confiar nele, confiro uma amostra das notas com você.

**Simulação de custo por pergunta**, com volumes de texto supostos:

| Caminho | Entrada | Saída | Custo |
| --- | ---: | ---: | ---: |
| Linear | 4 mil | 600 | US$ 0,0007 |
| Agentic, pior caso | 29 mil | 1,9 mil | US$ 0,0039 |

Os dois cabem no teto de US$ 0,01. Se o modelo gastar tokens de raciocínio, a saída sobe.

### Tracing: Langfuse Cloud

O [plano gratuito](https://langfuse.com/pricing) inclui 50 mil unidades por mês e 30 dias de histórico. Hospedar o Langfuse exige [sete serviços e uma máquina de 4 núcleos e 16 GB](https://langfuse.com/self-hosting/deployment/docker-compose), pesado demais para quem só quer clonar. Sem as chaves do Langfuse, o projeto roda normalmente e grava o diagnóstico em arquivo.

### Evals

- **Busca:** recall@k e MRR em código próprio. São contas simples, sem LLM e sem custo de juiz.
- **Resposta:** [Ragas](https://github.com/vibrantlabsai/ragas) para fidelidade e correção. Checagens próprias para citação, versão, regra pela data e recusa.

**Escolha de Igor:** medir a busca em todas as combinações e a resposta só em três finalistas: linear, com reranker e agentic. Com 50 perguntas, são 150 respostas julgadas. Estimo de US$ 3 a 6 por rodada completa, com confiança baixa.

### Demo e deploy

| Opção | A favor | Contra |
| --- | --- | --- |
| **Streamlit** | Rápido de construir e bom para tabelas de diagnóstico | Menos liberdade visual |
| Next.js | Melhor acabamento, como no Metric Investigator | Uma segunda aplicação, inviável no prazo |

### Demo pública: gravada e pergunta ao vivo

- **Execuções gravadas:** exemplos reais, identificados como gravados. Ficam em arquivo e funcionam mesmo com o banco fora do ar.
- **Ao vivo:** 5 perguntas por visitante e 50 no total, por dia (era 1 por visitante até 22/12/2026), no fluxo agentic **sem rerankers locais**. O [Streamlit Community Cloud](https://docs.streamlit.io/deploy/streamlit-community-cloud/manage-your-app) oferece até 2,7 GB de memória, apertado para eles. A página avisa quando a configuração ao vivo for diferente da vencedora.

O Hugging Face Spaces, alternativa natural, agora [pede plano pago](https://huggingface.co/docs/hub/spaces-overview) para rodar Docker.

**Proteção da chave, em três camadas:**

1. Limite por visitante. O próprio Streamlit avisa que o [IP pode ser falsificado](https://docs.streamlit.io/develop/api-reference/caching-and-state/st.context), então esta camada só contém o uso comum.
2. Teto diário para todos os visitantes somados. É a proteção principal.
3. Limite de gasto rígido no projeto da OpenAI.

As camadas 1 e 2 reaproveitam a lógica de `limites.py` do Metric Investigator.

**Riscos do Supabase:** o [plano gratuito](https://supabase.com/pricing) pausa o projeto após uma semana sem uso e permite dois projetos ativos. Dá para usar o mesmo projeto do Metric Investigator, em um schema separado. O índice publicado, com os vetores maiores da onda 6c, ocupa cerca de 60 MB dos 500 MB gratuitos (medido em 22/12/2026).

### Dois modos no clone

| Modo | O que inclui | Primeira execução |
| --- | --- | --- |
| **Leve**, padrão | Vetorial, BM25, RRF e agentic | Baixa os PDFs e indexa pela API |
| **Completo** | Mais os rerankers locais | Baixa os modelos e indexa por vários minutos |

Assim, `docker compose up` funciona com uma chave, sem esperar downloads grandes. O README avisa a diferença.

## Azure AI Search: vale a pena?

**Vale para a sua trilha, mas não neste prazo.** O [plano gratuito](https://learn.microsoft.com/en-us/azure/search/search-limits-quotas-capacity) tem 3 índices e 50 MB, provavelmente suficiente para o vetorial e o BM25 de uma configuração. Mas ele acrescenta conta, credenciais e mais uma linha na matriz, e a Microsoft pode apagar serviços gratuitos inativos.

O que faço agora é isolar a busca atrás de uma interface única. Depois da publicação, o Azure entra como uma PR própria, comparada com o mesmo gabarito. "Troquei o motor de busca e medi a diferença" é um bom argumento para vagas em empresas que usam Microsoft.

## O que ainda não sei

- Se o mLateOn ordena melhor que os cross-encoders neste manual. Os evals respondem.
- Se a leitura do PDF acerta a estrutura inteira. É a prova de risco.
- Quanto tempo leva a indexação do zero em outra máquina.
- O `gpt-6-luna` não mostra uma versão com data na documentação. Um ajuste do fornecedor pode mudar resultados, então cada relatório registra a data.

As versões exatas serão travadas no `uv.lock` na primeira onda.
