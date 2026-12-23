# Assistente do Manual do eSocial

[Read in English](README.md) · **[Ver o case](https://esocial-docs-rag.streamlit.app/?lang=pt)** · [Abrir a demo](https://esocial-docs-rag.streamlit.app/demo)

**Um assistente que responde perguntas sobre um manual do governo de 435 páginas, mostra a frase exata e a página, e avisa quando o manual não responde. Em 16 perguntas guardadas até o fim, acertou 38 de 48 execuções e não atingiu a meta de lançamento que eu tinha definido. É um estudo de caso, não um produto lançado.**

- **Problema.** O eSocial é por onde as empresas enviam dados da folha ao governo. O manual passa de 400 páginas e muda várias vezes por ano. Achar a regra certa, na versão certa, leva tempo, e um LLM sozinho pode inventar uma.
- **Solução.** O assistente busca no manual, responde com a frase citada e o link da página, e recusa quando não acha evidência.
- **O que tem de diferente.** Busca e resposta são medidas separadamente, então cada erro tem endereço. O código confere se cada citação existe no manual.
- **Resultados.** Na prova final, nunca recusou uma pergunta que o manual responde, nem inventou resposta quando não havia. Cada pergunta custa cerca de US$ 0,001 e leva 7 segundos (mediana).
- **Por que não foi lançado.** Duas vezes, apresentou como regra geral algo que só vale em uma situação. Um erro desses já bloqueia o lançamento.

| Você quer | Comece por aqui |
|---|---|
| Entender o valor, sem código | [Página do case](https://esocial-docs-rag.streamlit.app/?lang=pt) e depois os [exemplos gravados](https://esocial-docs-rag.streamlit.app/demo) |
| Avaliar a engenharia | [Modo técnico](https://esocial-docs-rag.streamlit.app/demo?tecnico=1), [fluxo da resposta](assistente/responder.py), [evals](evals/README.md) e [decisões](docs/decisoes.md) |
| Fazer a sua pergunta | [Demo ao vivo](https://esocial-docs-rag.streamlit.app/demo?nova=1): 5 perguntas grátis por dia e, depois, a [sua chave da OpenAI](#a-sua-chave-da-openai) |
| Clonar e adaptar | [Rodar na sua máquina](#rode-na-sua-máquina), [usar outro documento](#usar-outro-documento) e [trocar a marca](#trocar-a-marca) |

![Uma resposta com a frase citada, e o modo técnico mostrando a posição de cada trecho na busca](docs/imagens/resposta.png)

A demo abre com exemplos gravados. A pergunta ao vivo está aberta como **versão de teste**: 5 grátis por visitante e 50 no total a cada 24 horas, ou mais com a sua chave da OpenAI. Se ninguém a visitou nas últimas 12 horas, ela pede um clique para acordar.

## Como funciona

```mermaid
flowchart LR
    pergunta([Pergunta]) --> versao[Escolhe a versão<br/>do manual<br/>código]
    versao --> busca[Busca<br/>por sentido]
    busca --> basta{Basta?<br/>LLM}
    basta -->|Não, 1ª vez| extra[Pede uma parte específica<br/>LLM]
    extra --> busca
    basta -->|Sim| escreve[Escreve, com citações<br/>LLM]
    escreve --> existe{A citação<br/>existe?<br/>código}
    existe --> sustenta{Sustenta a<br/>afirmação?<br/>LLM}
    sustenta -->|Sim| resposta([Resposta com fontes])
    existe -.->|Não, 1ª vez| escreve
    sustenta -.->|Não, 1ª vez| escreve
    sustenta -.->|Não, 2ª vez| recusa([Não encontrei no manual])
```

- **O código confere cada citação.** Ela precisa estar no manual, palavra por palavra, na versão certa.
- **Uma segunda leitura confere o sentido.** O que falha volta uma vez. Se falhar de novo, a informação extra é cortada, e a resposta que perde a parte principal vira recusa.
- **As versões nunca se misturam.** Algumas regras dependem da data do fato, então cada versão tem o seu índice.
- **No máximo uma busca extra.** Ela segue uma remissão ou pede uma parte pelo nome, como "Prazo de envio do S-2230". Um teste garante o limite.

## Qual busca funciona melhor?

Comparei jeitos de cortar e de buscar no manual, com 27 perguntas e 39 fontes conhecidas:

| Busca | Fontes no top 5 | recall@5 | MRR |
|---|---|---|---|
| Corte por tamanho, por sentido | 24 | 0,67 | 0,58 |
| Corte por tamanho, híbrida | 29 | 0,78 | 0,66 |
| Corte por item do manual, híbrida | 32 | 0,80 | 0,71 |
| A mesma, com reranker local (mLateOn) | 34 | 0,87 | 0,74 |
| **Corte por item, por sentido, embedding maior** | **35** | **0,89** | **0,77** |

- **Cortar pelos itens do próprio manual venceu o corte por tamanho.**
- **A busca por palavra (BM25) atrapalhou as perguntas do dia a dia.** As pessoas não usam os termos do manual.
- **O embedding maior dispensou o reranker.** Indexar custa US$ 0,18 em vez de US$ 0,03, sem modelo local para rodar.

As quatro primeiras linhas estão no [relatório da busca](docs/relatorios/onda-3-busca.md), e a última está nele e na [comparação posterior](docs/decisoes.md).

## A resposta está certa?

| Versão | 32 perguntas | Palavras do dia a dia | Citações que não sustentam a afirmação |
|---|---|---|---|
| Corte por tamanho, uma busca | 19 de 32 | não medido | – |
| Melhor busca da primeira rodada, uma busca | 20 de 32 | não medido | – |
| Com a busca extra | 27 de 32 | não medido | – |
| Antes da última troca de busca, duas rodadas | 50 de 64 | 7 de 10 | 1 grave e 2 leves |
| **Atual, duas rodadas** | **55 de 64** | **19 de 20** | 1 leve, mais 2 nas do dia a dia |

### A prova final

As 16 perguntas reservadas rodaram três vezes, com a versão congelada e a regra [publicada antes](docs/decisoes.md):

| Medida | Meta | Resultado | |
|---|---|---|---|
| Respostas certas | 39 de 48 | 38 | Não atingiu |
| recall@5 | 0,85 | 0,846 | Não atingiu |
| MRR | 0,70 | 0,68 | Não atingiu |
| Fidelidade (Ragas, uma rodada) | 0,90 | 0,97 | Atingiu |
| Recusa indevida | até 10% | 0 de 39 | Atingiu |
| Custo por pergunta | US$ 0,01 | US$ 0,0012 | Atingiu |
| Citações graves | 0 | 2 | **Bloqueia o lançamento** |

Três das dez erradas foram falha no código que dá a nota: o assistente disse, corretamente, que não tem aquela versão do manual. Sem a falha, seriam 41 de 48. Mantive o número oficial, porque a regra veio antes, e as outras metas não atingidas bloqueariam o lançamento de qualquer forma.

Um LLM mais forte dá as notas, e eu confiro cada citação suspeita. Grave é a que poderia levar alguém a fazer algo errado.

**Leia com cuidado:** as 32 e as do dia a dia também serviram para escolher a versão, todos os conjuntos são pequenos, e as notas variam alguns pontos entre rodadas. O método, todos os números e os arquivos estão em [evals/README.md](evals/README.md).

## Do zero à produção

Eu defini o produto, tomei as decisões e dirigi um agente de código. Ele escreveu o código, com o Claude Code. Cada entrega só avançou depois do meu teste e do meu merge.

| Etapa | O que aconteceu | Onde ver |
|---|---|---|
| **1. Problema e desenho** | Objetivos, metas e travas de lançamento escritos antes do código | [Expectativas](docs/01-expectativas.md), [desenho](docs/02-desenho.md), [especificação](docs/especificacao.md) |
| **2. Prova de risco** | Dá para ler o PDF bem o bastante para citar item e página? | [PR 1](https://github.com/igorazevedo3/esocial-docs-rag/pull/1) |
| **3. Busca** | Índice, busca híbrida e comparação de 10 configurações | [PR 2](https://github.com/igorazevedo3/esocial-docs-rag/pull/2), [PR 3](https://github.com/igorazevedo3/esocial-docs-rag/pull/3) |
| **4. Resposta** | Citações conferidas, depois a busca extra e o juiz | [PR 4](https://github.com/igorazevedo3/esocial-docs-rag/pull/4), [PR 5](https://github.com/igorazevedo3/esocial-docs-rag/pull/5) |
| **5. Correção das citações** | Confirmei citações que não sustentavam a afirmação, e entrou a segunda leitura | [PR 6](https://github.com/igorazevedo3/esocial-docs-rag/pull/6) |
| **6. Página e API** | Feitas a partir de um protótipo que aprovei antes | [PR 7](https://github.com/igorazevedo3/esocial-docs-rag/pull/7) |
| **7. Palavras do dia a dia** | A primeira correção não atingiu a regra e ficou de fora. Uma busca nova passou | [PR 8](https://github.com/igorazevedo3/esocial-docs-rag/pull/8), [PR 9](https://github.com/igorazevedo3/esocial-docs-rag/pull/9) |
| **8. Prova final** | As reservadas rodaram uma vez. A meta não foi atingida, e o projeto virou estudo de caso | [Decisões](docs/decisoes.md) |
| **9. Pergunta ao vivo** | Uma correção para o erro que bloqueou o lançamento não atingiu a regra. A pergunta abriu mesmo assim, como teste, com aviso e limite | [PR 12](https://github.com/igorazevedo3/esocial-docs-rag/pull/12), [Decisões](docs/decisoes.md) |

### As decisões que moldaram o produto

| Escolhi | Em vez de | Por quê |
|---|---|---|
| Uma página simples para o RH, com modo técnico | O diagnóstico da busca sempre aberto | Quem tem a dúvida vem primeiro. Quem avalia está a um clique |
| Manter a regra de aprovação quando uma correção ficou a uma pergunta dela | Uma exceção, que o agente de código recomendou | Uma regra que cede depois do resultado não prova nada |
| Travas além das médias: resposta inventada e citação grave bloqueiam o lançamento | Só uma nota média | Uma resposta errada e confiante pode custar mais que uma recusa |
| Melhorar a busca antes da prova final | Publicar com metas não atingidas | Duas metas estavam abaixo |
| Abrir a pergunta ao vivo como teste, com o resultado da prova na tela | Deixar só exemplos gravados | Quem tem a dúvida precisa poder perguntar, sabendo que a resposta pode errar |
| Depois das perguntas grátis, a chave do visitante | Aumentar a cota grátis | Quem quer mais continua, e o meu gasto fica limitado |
| Publicar como estudo de caso | Baixar a meta depois do resultado | A meta existe para este momento |

### O que deu errado e mudou o caminho

- **O embedding melhor foi recusado no começo.** A regra de escolha somava dois jeitos de cortar o manual, e o que não usamos o puxou para baixo. O dado estava ali desde a terceira entrega.
- **O gabarito era fácil demais.** As perguntas costumavam citar o evento ou o campo. O meu teste, com palavras comuns, mostrou a falha.
- **O juiz e eu discordávamos por causa da tela.** A concordância foi 11, 10 e depois 15 de 15, quando a página passou a perguntar um fato por vez.
- **Comparação justa pede o mesmo momento.** Entre duas medições, a mesma versão caiu de 53 para 50 respostas certas, sem mudança que explique.
- **As avaliações gastaram créditos da API sem aviso.** Reclamei, e agora toda rodada paga pede estimativa e a minha autorização antes.

As [decisões](docs/decisoes.md) trazem a lista completa.

## A sua chave da OpenAI

Depois das perguntas grátis, a demo aceita a sua chave. Uma pergunta custa cerca de US$ 0,001, na sua conta.

- **Ela não é gravada.** A chave fica na memória da sua sessão, no servidor da demo, e some ao recarregar a página. Ela não vai para o banco, o log nem o Langfuse. Há [testes](tests/test_banco.py) para isso.
- **Ela nunca é trocada.** Uma pergunta que começa com a sua chave só usa a sua chave. Se ela falhar, a da página não entra no lugar.
- **Crie uma chave só para isso,** com [validade curta e limite de gasto](https://help.openai.com/en/articles/5112595-best-practices-for-api-key-safety), e revogue no fim. Se preferir não enviar uma chave ao servidor de outra pessoa, rode o projeto na sua máquina.

## Rode na sua máquina

Precisa de Docker e de uma [chave da OpenAI](https://platform.openai.com/api-keys) com crédito. Indexar custa cerca de US$ 0,18, uma vez.

```bash
git clone https://github.com/igorazevedo3/esocial-docs-rag.git
cd esocial-docs-rag
cp .env.example .env    # preencha a OPENAI_API_KEY
docker compose up       # baixa o manual, liga o banco e indexa
```

- **Página:** http://localhost:8501, com a demo em http://localhost:8501/demo. Os exemplos gravados abrem sem chave. Para perguntar, espere a indexação terminar.
- **API:** http://localhost:8010/docs. `POST /perguntar` responde, e `GET /exemplos/acidente` devolve um exemplo gravado.
- **Terminal:**

```bash
docker compose run --rm app exemplo acidente
docker compose run --rm app perguntar "Até quando comunico um acidente de trabalho?"
docker compose run --rm app buscar "Alterei a jornada de um empregado. O que envio?"
```

Com `--diagnostico`, o `perguntar` mostra a busca e a conferência. No `buscar`, use `--modo`, `--chunking` e `--versao` para comparar configurações. Cada pergunta fica registrada em `dados/execucoes.jsonl`.

Para desenvolver, use o [uv](https://docs.astral.sh/uv/):

```bash
uv sync
docker compose up -d banco
uv run --env-file .env python -m assistente indexar
uv run --env-file .env streamlit run pagina.py
./scripts/verify.sh
```

**Privacidade:** as perguntas vão para a OpenAI. Não inclua dados pessoais. A página pública não grava a pergunta nem o IP: guarda só um código do visitante, usado no limite e apagado depois de 24 horas, quando chega a pergunta seguinte.

**Para publicar a sua cópia:** siga a parte 2 do [.env.example](.env.example). Ela prepara o Supabase, copia o índice e liga o limite de perguntas.

## Usar outro documento

O projeto foi feito para este manual. Outro documento pede mudança no código, e não só um arquivo novo:

| O quê | Onde |
|---|---|
| Endereço, data e hash de cada PDF | `assistente/fontes.py`, mais as versões listadas em `responder.py` e `api.py` |
| Como reconhecer títulos e itens | `assistente/itens.py`. É a maior mudança: ele segue o padrão visual deste manual |
| Como a pergunta cita uma versão | `assistente/versao.py` |
| Instruções para o LLM | começo de `assistente/responder.py` |
| Exemplos gravados | `assistente/exemplos/` |
| Perguntas com resposta conhecida | `evals/gabarito/`. Sem elas, não dá para saber se funciona |

## Trocar a marca

| O quê | Onde |
|---|---|
| Nome, assinatura e links | `assistente/marca.py` |
| Cores e fontes | `.streamlit/config.toml`, topo de `assistente/case.css` e o estilo em `demo.py` |
| Logo | `assistente/logo-iamv.png` |
| Textos da página do case | `assistente/textos_case.py` |

## Tecnologias

| Parte | Feita com |
|---|---|
| Resposta | LangGraph, OpenAI `gpt-6-luna` |
| Busca | Postgres com pgvector, `text-embedding-3-large`. BM25 e rerankers locais para comparação |
| Leitura do PDF | pdfplumber |
| Página e API | Streamlit, FastAPI |
| Avaliação | Juiz `gpt-6.1-terra`, Ragas, conferência humana |
| Hospedagem | Streamlit Community Cloud, Supabase |
| Observabilidade | Langfuse, opcional |

```text
assistente/  leitura, busca, resposta, API e exemplos gravados
pagina.py    a entrada. case.py é a página do case, e demo.py, a conversa
evals/       perguntas, notas e resultados
docs/        desenho, especificação, plano e decisões
scripts/     verify.sh: estilo, tipos e testes, sem chamar o LLM. supabase.sql: prepara o banco público
```

## Limitações

- **Pode transformar um caso particular em regra geral.** Foi o erro que bloqueou o lançamento. [Uma correção foi testada](docs/decisoes.md) e não foi adotada: a suposição sumiu, mas o assistente passou a recusar perguntas que deveria responder.
- **Ele pode errar.** Confira no manual antes de agir. É um projeto independente, não um canal oficial.
- **Cobre duas versões do manual,** 05.2025 e 13.2026, e não trata de leis nem de multas.
- **Cada pergunta é independente.** Ele não lembra da anterior.
- **Às vezes omite um dos fatos pedidos.** Três perguntas falharam nas duas rodadas por isso.
- **Testado só no Chrome.** Ainda não foi testado com usuários.

## Contribuir

Forks e pull requests são bem-vindos: veja o [CONTRIBUTING.md](CONTRIBUTING.md#como-contribuir). Para avisar de um problema de segurança em particular, veja o [SECURITY.md](SECURITY.md#segurança).

## Licença

Código sob [MIT](LICENSE). O nome e o logo da IAMV Consulting não entram na licença: troque na sua cópia.

Feito por [Igor Vaz](https://www.linkedin.com/in/igor-vaz/) · [IAMV Consulting](https://lp.iamv-consulting.com.br/).

O manual é publicado pelo [governo federal](https://www.gov.br/esocial/pt-br/documentacao-tecnica) sob licença CC BY-ND 3.0. Este repositório não redistribui o arquivo. Só cita trechos curtos, com a fonte.
