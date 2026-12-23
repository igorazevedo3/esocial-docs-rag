# Decisões e o que deu errado

Um registro por onda. As escolhas de tecnologia, com alternativas e medições, estão em [tecnologias](03-stack.md).

## Onda 1: leitura do PDF

### Decisões

| Decidi | Em vez de | Por quê |
| --- | --- | --- |
| Reconhecer títulos e itens pelo negrito | Usar só o texto da linha | "S-2200" e "1.2" aparecem o tempo todo como citação no meio das frases. O negrito separa título de citação. |
| Aceitar número sem negrito quando ele é o próximo da sequência, começa uma frase e a linha anterior não termina citando um item | Exigir negrito sempre | O manual deixa cerca de 95 itens por versão sem negrito, quase todos no terceiro nível. |
| Tratar cada termo do glossário como um item | Deixar o glossário como um texto único | Uma pergunta sobre "agentes nocivos" deve citar a definição, e não um anexo de cinco páginas. |
| Transformar cada linha de tabela em `célula \| célula` | Descartar tabelas ou guardar imagens | O texto continua pesquisável e fica no item em que a tabela aparece. |
| Identificar item repetido por número e página | Usar só o número | O próprio manual repete números: `S-1202` 9 e 9.1, e `S-2500` 2.1. |
| Usar a edição limpa da versão 05.2025 | Usar a edição "com marcações" | A limpa não traz os destaques das mudanças. |
| Conferir o SHA-256 do PDF ao baixar | Confiar no link | Se o governo trocar o arquivo, o gabarito pode deixar de valer. O comando para e avisa. |
| Não guardar no repositório o PDF nem o texto lido | Publicar os dados prontos | A licença CC BY-ND não permite distribuir versão modificada. |
| Pular no CI os testes que usam os PDFs | Baixar os PDFs a cada execução | O CI não depende do site do governo. Esses testes rodam na máquina de quem baixou o manual. |

### O que deu errado

| Problema | Como apareceu | Correção |
| --- | --- | --- |
| 23 títulos de evento não foram reconhecidos | A contagem não batia com o sumário | O travessão do título não está em negrito. A leitura passou a ignorar pontuação nessa conta. |
| "1 - Produtor" e "1.146/70" viraram itens | Quebras na numeração | A regra do número ficou mais estrita, com teste para cada caso. |
| Itens com o número sozinho na linha, antes de uma tabela, sumiram | Quebras na numeração do `S-1260` e do `S-5003` | A regra passou a aceitar o número sozinho. |
| Itens sem negrito foram engolidos pelo item anterior | Uma frase do gabarito, no `S-1020` 1.4.1, não foi encontrada | Entrou a segunda regra da tabela acima. |
| A primeira versão dessa regra ainda perdia itens | Revisão da lista de números que ficaram dentro de outros itens | A regra exigia ponto final na linha anterior, mas títulos não têm ponto. Agora ela olha se a linha anterior cita um item. |
| Glossário e Anexo II ficaram dentro do `S-8299`, o último evento | O último item do evento tinha mais de 2.400 palavras | Os anexos viraram seções próprias. |

O teste do sumário não pegou os dois últimos problemas, porque todos os eventos estavam lá. Eles só apareceram olhando o tamanho dos itens e o que ficou dentro deles.

### Conferência visual

Sorteei 30 itens das duas versões (`uv run python -m assistente sortear 30 --semente 7`). O Claude comparou o texto lido com a imagem do começo e do fim de cada item no PDF. Os 30 tinham início, fim e seção corretos.

### Limites conhecidos

- Tabelas com células mescladas ou cabeçalho em mais de uma linha podem sair desalinhadas.
- Alguns itens são longos. O maior tem cerca de 3.400 palavras (`S-1200` 5.1, versão 13.2026). A divisão em trechos é assunto da onda 2.
- As regras foram feitas para este manual. Outro PDF exigiria novas regras.

## Onda 2: índice e busca

### Decisões

| Decidi | Em vez de | Por quê |
| --- | --- | --- |
| Trechos de até 300 palavras nos dois cortes, com 50 repetidas no corte por tamanho | Tamanhos diferentes para cada corte | Com o mesmo teto, a comparação mede onde se corta, e não quanto texto cabe. Os números são um ponto de partida comum, sem medição. |
| Título sozinho vira cabeçalho dos itens de dentro dele | Um trecho por item, sempre | Cerca de 500 itens por versão são só um título. Como trecho, apareceriam na busca sem responder nada. |
| O corte por tamanho não recebe cabeçalho | Dar o cabeçalho aos dois | Ele é a linha de base. O cabeçalho é parte do que o corte por item oferece. |
| O id do trecho é calculado a partir do conteúdo | Numerar em sequência | Indexar de novo não duplica nem paga de novo. Se um item muda, só ele é refeito. |
| Vetores em uma tabela separada, com o nome do modelo | Uma coluna no trecho | A onda 3 compara dois modelos de embedding sem mudar o banco. |
| Um índice BM25 por versão e por corte | Um índice só, com filtro | A versão errada não tem como aparecer, e as palavras raras são contadas dentro de cada versão. |
| Cada busca entrega 50 candidatos à fusão | Entregar 20 | Um trecho em 30º nas duas listas ainda pode subir. A busca já compara tudo, então o custo é o mesmo. |
| Parar com aviso quando faltam vetores | Buscar no que existe | Um índice pela metade daria uma resposta pior sem ninguém perceber. |
| Testar o banco no CI com vetores falsos | Chamar a OpenAI no CI | O teste é grátis, não precisa de chave e tem resultado conhecido. |

### O que apareceu nas primeiras buscas

Não ajustei nada por causa destes casos. A onda 3 mede com o gabarito inteiro. Posições na versão 13.2026, com o corte por item:

| Pergunta | Trecho | Vetorial | BM25 | Híbrida |
| --- | --- | ---: | ---: | ---: |
| O que é rubrica? | Definição no glossário | 7º | fora dos 50 | 40º |
| Alterei a jornada em 20/12/2026. Que orientação sigo no S-2206? | `S-2206` 1.6, que remete à regra | 1º | 1º | 1º |
| A mesma | `S-2200` 10.4, a regra **antiga** | 12º | 4º | 4º |
| A mesma | `S-2200` 10.10, a regra nova | 8º | 27º | 10º |

- **A híbrida pode piorar a vetorial.** Na primeira pergunta, "rubrica" aparece em trechos demais para o BM25 distinguir a definição, e a fusão empurra o trecho certo para baixo.
- **A regra da data errada chega antes da certa.** É a falha que o desenho previa, e o motivo da busca extra do agentic.

### Limites conhecidos

- Quando uma tabela longa é dividida, só a primeira parte leva o cabeçalho das colunas.
- No BM25, `demissão` não encontra `demissões`. A busca vetorial precisa cobrir isso.

## Onda 3: medir a busca

### Regras escritas antes da primeira medição

- **Perguntas:** as 27 do gabarito de desenvolvimento que têm fonte. As reservadas ficam para a onda 7.
- **Versão:** cada pergunta busca nas versões das suas fontes. Escolher a versão é papel do fluxo da onda 4, e aqui ela é dada. Assim, a medição isola a busca.
- **Fonte encontrada:** a frase do gabarito está inteira no trecho, sem contar espaços e quebras de linha.
- **Escolha do embedding:** conta as fontes que a busca vetorial pôs entre as 5 primeiras, somando os dois cortes (78 fontes). Se o `3-large` não vencer por mais de 2 fontes, fica o `3-small`, que custa 6,5 vezes menos.
- **Latência:** tempo de espera de quem pergunta. Entram o embedding da pergunta, a busca e o reranker. Não entram carregar o modelo nem preparar os vetores do mLateOn, que se faz antes. Pergunta com duas versões soma as duas buscas.
- **Rerankers:** medidos um de cada vez, no mesmo processo, depois de uma chamada de aquecimento.
- **Melhor busca da matriz:** a que põe mais fontes entre as 5 primeiras. Se outra ficar a até 2 fontes dela, conta como empate e vence a de menor latência mediana. Ela vira o finalista "reranker" da onda 4, mesmo que não use reranker.
- **Embedding da pergunta:** calculado uma vez por pergunta e modelo. Todas as linhas usam o mesmo vetor e o mesmo tempo medido, para a rede não favorecer uma linha.

### Decisões

| Decidi | Em vez de | Por quê |
| --- | --- | --- |
| Calcular os vetores do mLateOn só para os trechos que aparecem entre os candidatos, e guardar em disco | Calcular os 4.647 trechos na indexação | Levou 7,5 minutos, e não os até 46 estimados no plano. Para quem pergunta, não muda nada: a latência não inclui esse preparo nos dois casos. |
| Rerankers como dependência opcional (`uv sync --extra completo`) | Instalar sempre | O modo leve continua sem baixar 1,8 GB de modelos. |
| Guardar os resultados das medições no repositório | Só o relatório | Todo número do README precisa apontar para uma execução real. Os arquivos não têm texto do manual. |

### Resultado

Os números estão no [relatório](relatorios/onda-3-busca.md).

- **Embedding:** ficou o `3-small`, pela regra. Na busca vetorial, somando os dois cortes, o `3-large` pôs 58 fontes entre as 5 primeiras e o `3-small` pôs 56. Ressalva: só no corte por item, o `3-large` foi claramente melhor, com 35 contra 32. Uma segunda rodada deu números idênticos.
- **Melhor busca, pela regra:** corte por item, híbrida, sem reranker. Ela pôs 32 de 39 fontes entre as 5 primeiras, com recall@5 de 0,80, abaixo da meta de 0,85, e MRR de 0,71.
- **A regra não separou bem as primeiras colocadas.** A busca só vetorial teve as mesmas 32 fontes e perdeu o desempate por 0,3 ms, o que é ruído. A híbrida com mLateOn acertou 2 fontes a mais e passou da meta, com recall@5 de 0,87, mas ficou dentro da margem de empate. Ela custa 0,1 s a mais por pergunta e precisa de 1,2 GB de modelo na máquina.
- **Na onda 4:** pela especificação, o finalista "reranker" segue com a melhor busca, que agora não tem reranker. A troca pelo mLateOn fica para o Igor decidir na revisão desta PR, e não foi feita.
- **O corte por item vence o por tamanho em todas as buscas sem reranker.** Com o mesmo limite de 2.000 tokens, a diferença aumenta: 0,87 contra 0,69 na híbrida.
- **Quase toda fonte perdida é culpa da ordenação.** Na melhor busca, as 7 perdidas foram encontradas, mas ficaram abaixo do 5º lugar. Nenhuma se perdeu na leitura.
- **Os dois rerankers acertaram o mesmo número de fontes.** O bge foi de 20 a 35 vezes mais lento: mediana de 6,8 s no corte por item e 12,2 s no por tamanho.

### O que deu errado

| Problema | Como apareceu | Correção |
| --- | --- | --- |
| O bge não carregava | `AttributeError` na primeira busca real | O módulo do cross-encoder precisa ser importado direto. |
| A primeira rodada de embeddings registrou um commit sem o código da avaliação | Conferência do arquivo de resultado | O código foi para o commit, e a rodada foi repetida uma vez, com números idênticos. A avaliação passou a registrar quando há arquivos sem commit. |
| A matriz registrou arquivos sem commit | O campo `codigo_sem_commit` | Eram o gerador do relatório e um teste, escritos enquanto a matriz rodava. O código que mede estava no commit `543b5ae`. |
| O `tiktoken` baixava um arquivo ao ser importado | Revisão antes do CI | O download passou a acontecer só quando a contagem é usada. |
| A cópia dos modelos copiou atalhos, e não os arquivos | O tamanho copiado era de 44 KB | Copiei os arquivos de verdade e apaguei as cópias duplicadas. |

**Decisão do Igor na revisão, em 22/12/2026:** manter a regra. A busca da onda 4 é a do corte por item, híbrida, sem reranker.

## Onda 4: resposta com citação

### Regras escritas antes da primeira execução

- **Duas configurações:** `ingenuo` (corte por tamanho, só vetorial) e `melhor-busca` (corte por item, híbrida). A especificação chama a segunda de "reranker". O nome mudou porque ela não usa um.
- **O que muda entre elas é só a busca.** Instrução, modelo, conferência e número de trechos são iguais.
- **Trechos enviados ao modelo:** os 5 primeiros, o mesmo corte do recall@5.
- **Modelo:** `gpt-6-luna`, com esforço de raciocínio `low`. É um ponto de partida, sem medição.
- **Citação válida:** a frase está inteira no texto do trecho citado e dentro de um item só. Espaços, tipo de aspas e tipo de travessão não contam. A frase precisa ter pelo menos 4 palavras.
- **Correção:** a resposta com problema volta uma vez. No segundo erro, vira `nao_encontrada`, sem afirmações.
- **Versão:** um padrão de texto a encontra na pergunta. Sem versão, vale a mais recente, e a resposta avisa. Com duas versões, esta onda usa só a mais recente e avisa. A comparação é da onda 5.
- **O que esta onda mede:** situação devolvida, citação da fonte do gabarito, tentativas, custo e tempo. Correção e fidelidade precisam do juiz e ficam para a onda 5.

### Mudanças depois da primeira execução

A primeira rodada nas 32 perguntas de desenvolvimento seguiu as regras acima (commit `e444629`). Lendo as respostas, mudei duas coisas:

- **Citação:** maiúsculas e a pontuação do fim deixaram de contar. Em M01 e F03, o modelo copiou um pedaço certo da frase, mas começou com maiúscula ou fechou com um ponto que não existe ali. A resposta era barrada duas vezes e virava recusa. A tela mostra sempre o texto original do manual.
- **Instrução:** ficou proibido afirmar o que os trechos não informam. O modelo escrevia "os trechos não informam o valor da multa" com uma citação que não sustentava isso.

### Decisões

| Decidi | Em vez de | Por quê |
| --- | --- | --- |
| O modelo devolve só o número do trecho e a frase. Item, página e link saem do índice | Pedir a referência completa ao modelo | Ele não tem como inventar um item ou uma página. |
| Uma recusa com citação ruim perde só essa afirmação | Pagar outra chamada para corrigir | O resultado já é uma recusa. |
| Achar a versão com um padrão de texto | Usar o modelo | É grátis e tem teste para cada caso. Um jeito de escrever que o padrão não prevê passa sem ser notado, e vale a versão mais recente. |
| Não reescrever a pergunta antes da busca, como o desenho previa | Reescrever na `melhor-busca` | A onda 3 mediu a busca com a pergunta original. Reescrever mudaria duas coisas ao mesmo tempo. |
| Langfuse instalado sempre e ligado só com as chaves | Dependência opcional | Funciona no Docker só preenchendo o `.env`. |
| Avaliar com 4 perguntas ao mesmo tempo | Uma por vez | As 64 respostas saem em cerca de 40 segundos. O preço é uma latência um pouco menos precisa. |

### Resultado

Os números estão no [relatório](relatorios/onda-4-resposta.md). Rodei duas vezes o mesmo código. Só a primeira rodada está no repositório:

- **`melhor-busca`:** 23 de 27 respondidas, 5 de 5 recusas certas e 25 de 39 fontes citadas, iguais nas duas rodadas.
- **`ingenuo`:** 21 de 27 na rodada oficial e 18 na repetição. As recusas certas foram 5 de 5 nas duas. O modelo varia, e diferenças pequenas não são confiáveis.
- **Recusa indevida:** 4 de 27 (15%), acima da meta de 10%. Três são comparações entre versões (V01, V02, V03), que dependem da onda 5. A outra é T06, em que a busca deixou a fonte em 25º lugar.
- **Resposta errada encontrada na leitura:** F03. A regra certa ficou em 8º, fora dos 5 trechos. O modelo respondeu com uma regra vizinha e citação verdadeira. **Conferir a citação prova que a frase existe, não que ela responde à pergunta.** Antes da mudança na conferência, este caso virava recusa por sorte.

### O que deu errado

| Problema | Como apareceu | Correção |
| --- | --- | --- |
| Citações certas eram barradas | M01 virava recusa na primeira pergunta real | Maiúscula e pontuação final deixaram de contar. |
| A chave recusada na busca não virava erro registrado | Revisão antes do teste com chave inválida | O fluxo passou a tratar também o erro do embedding. |
| O gabarito diz que o manual não menciona vale-transporte, mas ele cita "vales-transporte" | A recusa de N05 mostrou o exemplo do `S-1010` 8.1 | Nada mudou. O manual não traz o percentual, então a recusa continua certa. O gabarito está congelado. |

### Limites conhecidos

- Célula de tabela com menos de 4 palavras não pode ser citada. O modelo precisa citar outra frase.
- Uma frase que atravessa dois itens é recusada, mesmo que exista no manual.
- O Langfuse foi testado com um receptor local. Não testei com uma conta de verdade. Se ele estiver fora do ar, a resposta sai, mas o comando demora alguns segundos a mais.

## Onda 5: agentic e medir a resposta

### Regras escritas antes da primeira execução

- **`agentic`:** a mesma busca da `melhor-busca`, com três peças a mais: uma busca por versão nas comparações, uma decisão "o que achei basta?" e no máximo uma busca extra.
- **Busca extra:** o modelo escreve novos termos e pode apontar itens citados nos trechos, como "S-2200, item 10.10". Até 5 trechos novos por versão entram junto dos primeiros.
- **Decisão com duas saídas, e não três:** basta ou falta algo. O desenho previa também recusar nesse ponto. Quem recusa é só quem escreve, para haver um lugar só.
- **Correção, com o juiz `gpt-6.1-terra`:** a resposta está certa quando traz todos os fatos de `deve_conter`, com qualquer redação, e não comete o `erro_critico`. Nas perguntas sem resposta, está certa quando a situação é `nao_encontrada` e nada foi inventado.
- **Sustentação:** o juiz diz, para cada afirmação, se as frases citadas a sustentam, lidas dentro do trecho de onde saíram.
- **Fidelidade:** Ragas, com o mesmo juiz, só nas respostas com situação `respondida`.
- **Suspeitas de trava:** inventar resposta, citação que não sustenta e regra da versão ou da data errada. O juiz aponta, e Igor confirma.
- **Conferência do juiz:** 15 respostas, com pelo menos 13 concordâncias. Até 7 são notas "errada", e o resto é "certa", sorteadas com semente fixa. Igor julga sem ver a nota do juiz. Se todas fossem "certa", concordar seria fácil demais.
- **Vencedora:** a de maior correção, entre as que não violam travas. Até 2 perguntas de diferença é empate, e vence a mais barata. A especificação não diz o que fazer se todas violarem. Nesse caso, a regra vale entre todas, e as violações precisam ser corrigidas antes da rodada reservada.
- **Ajustes:** posso mudar instruções e código olhando só as perguntas de desenvolvimento. Cada mudança depois da primeira rodada fica registrada aqui.

### Mudanças depois da primeira rodada

A primeira rodada deu 15, 15 e 21 respostas certas de 32 (`ingenuo`, `melhor-busca` e `agentic`). Lendo os erros, mudei duas coisas, uma vez só:

- **Instrução de escrita, igual para as três:** pedia afirmações "curtas", e o modelo cortava condições, exceções e próximos passos. Agora pede a resposta completa.
- **Juiz:** cobrava prova da frase "Respondi pela versão mais recente", que é escrita pelo código. Agora ignora essa linha.

Depois disso, parei. Parte dos erros que sobraram parece rigor do juiz, e quem decide isso é a conferência de Igor.

### Decisões

| Decidi | Em vez de | Por quê |
| --- | --- | --- |
| A busca extra pode abrir um item pelo número | Só trocar as palavras da busca | O manual remete a itens o tempo todo. Pedir "S-2200, item 10.10" é exato. |
| O juiz marca fato por fato, e o código decide a nota | Pedir ao juiz "certa ou errada" | A regra fica visível e testada, e dá para ver qual fato faltou. |
| O resultado guarda o id dos trechos, e não o texto | Guardar o que o modelo leu | A licença não permite redistribuir o manual processado. |
| Ragas em um grupo separado, sem estatística de uso | Instalar para todos | Ele traz dezenas de pacotes, e quem só usa o assistente não precisa. |
| Publicar a primeira rodada depois da mudança | Publicar a melhor | A repetição deu 26 certas no `agentic`, contra 24. Escolher a maior seria enganar o leitor. |

### Primeira conferência: 11 de 15, abaixo do mínimo de 13

As notas não valeram. As quatro discordâncias foram para o mesmo lado: Igor aceitou, e o juiz recusou.

- **O juiz foi literal demais (M04 e F03).** Em F03, "envie o S-2206 para mostrar a mudança" só faz sentido se o código 4 podia ser usado, e ele cobrou a frase escrita.
- **A tela pedia uma nota geral (V05 e M01).** O juiz marca fato por fato, e Igor julgava o conjunto. M01 trouxe 1 dos 3 fatos.

O que mudei, uma vez só:

- **Juiz:** compara o sentido, aceita resposta mais específica e aceita consequência necessária. Continua recusando fato omitido.
- **Tela:** Igor responde às mesmas perguntas do juiz, e a mesma regra calcula a nota.
- **Suspeitas de trava:** passam a ser confirmadas em todas as configurações. Antes, só na líder, e ela podia ser eliminada por ser a única olhada.
- **Escrita, igual para as três:** cada afirmação só com o que as frases dela sustentam. Igor confirmou 2 violações no `agentic` (M05 e V01).

A segunda conferência usa outras 15 respostas. Repetir as mesmas mediria se o juiz decorou, porque ele foi corrigido com base nelas. **O juiz corrigido ainda discorda de 4 daquelas 15**, então a segunda conferência pode não passar.

### Resultado

Os números estão no [relatório](relatorios/onda-5-resposta.md) e **dependem da segunda conferência**.

- **O `agentic` lidera nas quatro medições:** 21, 24, 26 e 27 certas de 32. As outras ficaram entre 15 e 20.
- **A subida de 24 para 27 é da régua, e não das respostas.** O juiz corrigido também dá 27 às respostas antigas.
- **O ganho vem quase todo das comparações entre versões.** É a busca por versão, e não só a busca extra.
- **As citações que não sustentam continuam.** O juiz suspeita de 6 respostas do `agentic`, contra 3 antes da mudança na escrita. Quase todas são informação a mais, depois da resposta principal. Pedir com jeito ao modelo não resolveu.

### O que deu errado

| Problema | Como apareceu | Correção |
| --- | --- | --- |
| O modelo leu os itens 10.10 e 10.11 e não disse o que eles pedem (M01) | Leitura das respostas erradas | A instrução passou a pedir isso, mas não resolveu. Continua aberto. |
| Os trechos do item apontado podem não caber nos 5 da busca extra | O item 18 do `S-1200` tem mais de 20 filhos | Entram primeiro os que a busca também achou. |

### Segunda conferência: 10 de 15, e a regra para a terceira

A segunda também não passou, com o juiz já corrigido. Nas cinco discordâncias, Igor marcou como presente um fato que o juiz não achou. Em quatro, os termos do fato não aparecem na resposta. A tela mostrava a lista de fatos ao lado da resposta, o que facilita confundir as duas.

Igor escolheu repetir às cegas, em vez de revisar só as cinco. Regras, escritas antes da terceira:

- **O juiz não muda**, nem as respostas. Só a tela: mostra a resposta e pergunta um fato por vez.
- **15 respostas novas**, sem as 7 perguntas em que Igor já soube a opinião do juiz.
- **Mínimo de 13**, como antes. O relatório mostra as três conferências. Repetir até passar, sem contar as que falharam, não provaria nada.
- **É a última.** Se não passar, as notas saem como "não validadas por pessoa", e o README diz isso.

### Terceira conferência: 15 de 15, e as notas valem

- **Com a tela que pergunta um fato por vez, Igor e o juiz concordaram em tudo.** O juiz e as respostas eram os mesmos da segunda. A leitura mais provável é que boa parte do desacordo vinha da tela, e não do juiz. Não dá para provar: as 15 respostas eram outras.
- **Ressalva:** 4 das 15 eram recusas certas, fáceis de julgar.
- **Vencedora: `agentic`**, com 27 de 32. As três configurações têm trava confirmada, então a regra vale entre todas. Ela passa a ser o padrão do comando `perguntar`.
- **Em aberto, e bloqueia o lançamento:** citações que não sustentam a afirmação, confirmadas em M02 e V01. A instrução não resolveu.

## Onda 5b: citação que sustenta a afirmação

Onda curta, fora do plano original. Igor confirmou travas de citação na onda 5 e escolheu corrigi-las antes da página.

### Regras escritas antes da primeira execução

- **`agentic-conferido`:** o `agentic` com uma etapa a mais, depois de escrever. Outra chamada ao `gpt-6-luna` lê cada afirmação com suas citações e diz se elas a sustentam.
- **Se não sustentam:** a resposta volta uma vez para correção, na mesma tentativa extra que já existia. O que falhar de novo é cortado. Se a primeira afirmação for cortada, vira `nao_encontrada`, porque é ela que responde à pergunta.
- **Se a correção sair pior,** com citação que não existe, vale a primeira versão, já sem o que não se sustentava.
- **Em uma recusa,** o que não se sustenta é cortado direto, sem outra chamada.
- **Comparação:** `agentic` e `agentic-conferido` na mesma rodada, com o mesmo juiz, sem mexer nele. Rodo duas vezes e publico a primeira.
- **Adoto se:** as suspeitas caírem nas duas rodadas, sem perder mais de 2 respostas certas em nenhuma. As suspeitas que sobrarem na rodada publicada, Igor confirma. A trava só fecha com zero confirmadas.

### Mudança depois da primeira medição

As duas primeiras rodadas passaram na regra de adoção: as suspeitas foram de 3 para 0 e de 4 para 1, e as certas, de 25 para 25 e de 27 para 25. Mesmo assim, não parei ali. O revisor derrubava respostas certas, as recusas indevidas subiram para 3 de 27 e as duas metas, de correção e de recusa, deixaram de ser atingidas.

Mudei a instrução do revisor uma vez: só reprovar por diferença que muda o que a pessoa faria, e não pedir citação para o que ela mesma contou na pergunta. A regra de adoção continua a mesma e vale para as duas rodadas novas.

### Segunda mudança, e a última

O ajuste anterior não melhorou. Somando as duas rodadas de cada versão, o revisor rigoroso deixou 1 suspeita e o afrouxado deixou 4, com as mesmas 50 respostas certas de 64.

O problema era usar um rigor só. Cortar uma informação extra não custa nada, e cortar a parte que responde vira recusa. O revisor agora diz se a afirmação é essencial e dá um de três vereditos. No que é extra, sai qualquer dúvida. No que é essencial, sai só o que está errado.

**Critério de parada, escrito antes de medir:** duas rodadas. Fica esta versão se a soma das suspeitas for de até 2 e a das certas, de pelo menos 50. Se não, volta o revisor rigoroso, porque a trava bloqueia o lançamento. Nos dois casos, não mexo mais na instrução. São as mesmas 32 perguntas, e cada ajuste me deixa mais perto de decorá-las.

### Resultado: a conferência foi adotada

- **Passou no critério de parada.** Nas duas rodadas, a versão final somou 1 suspeita e 53 certas. O limite era 2 suspeitas e o mínimo era 50 certas. Contra o `agentic` da mesma rodada, as suspeitas caíram de 3 para 1 e de 4 para 0, e as certas, de 27 para 27 e de 27 para 26.
- **`agentic-conferido` vira o padrão** do `perguntar`.
- **Ponto fraco:** as recusas indevidas foram 1 e 4 de 27. A segunda rodada passou da meta de 10%.
- **Resultado otimista:** é a terceira versão do revisor, medida nas mesmas 32 perguntas.
- **A trava segue aberta** até Igor conferir a suspeita que sobrou, V01.

### O que deu errado: gastei créditos sem avisar

Rodei seis rodadas de avaliação sem dizer o custo antes, e Igor reclamou. As respostas e o juiz custaram US$ 1,77. O Ragas e o pedaço interrompido do juiz gastaram à parte, sem registro. Interrompi a sexta rodada no meio do juiz e, com a autorização de Igor, julguei as respostas já gravadas, sem o Ragas. Por isso essa rodada não tem fidelidade.

**O que mudou:** o juiz ganhou a opção `--sem-ragas`, e as instruções globais de Igor para agentes agora pedem estimativa e autorização antes de gastar mais de US$ 0,10.

### Igor achou uma recusa errada no roteiro

- **O que houve:** "Até quando comunico um acidente de trabalho?" voltou como `nao_encontrada`. No meu teste, a mesma pergunta tinha sido respondida.
- **Causa:** a busca, e não a conferência nova. O trecho do prazo ficou em 7º, e o modelo lê 5. A segunda busca depende das palavras que o modelo escolhe, e naquela vez não trouxe o trecho.
- **Correção:** quando o modelo decide buscar mais, ele também lê do 6º ao 10º da primeira busca. Isso não depende da consulta nova.
- **Conferido:** 4 respostas certas em 4 com a mesma pergunta, 1 em 1 com "Qual o prazo da CAT?", e a do salário mínimo seguiu recusada. Nas rodadas gravadas, a simulação não perdeu nenhuma fonte e ganhou 1 em 468, então o ganho nas 32 perguntas deve ser pequeno.
- **O que isso mostra:** o gabarito tem essa pergunta com outra redação, e nela tudo funciona. As 32 perguntas não medem bem a mudança de palavras.
- **Pendente:** os números da onda 5b são do commit `7d41915`, anterior a esta correção. Medir de novo é gasto e depende da autorização de Igor.

### V01 confirmada: a trava segue aberta

Igor confirmou a suspeita, com gravidade baixa: a resposta omitiu "se optante pelo registro eletrônico", mas os fatos do gabarito estão certos. A regra foi escrita antes de medir e não distingue gravidade, então não a afrouxo depois do resultado. A trava precisa ser resolvida antes da onda 7.

## Onda 6: API e página

### Regras escritas antes do código

- **Um caminho só.** Terminal, API e página chamam a mesma função e mostram o mesmo registro, o que já ia para `execucoes.jsonl`. Um teste compara as três saídas para cada exemplo gravado.
- **Exemplos gravados:** quatro perguntas, gravadas com o código desta onda e identificadas como gravadas. Abrem sem chave e com o banco desligado.
- **O que o exemplo guarda:** a resposta, as frases citadas com a fonte e a posição de cada trecho. O texto dos outros trechos não vai para o repositório.
- **Diagnóstico:** posição na busca vetorial, na BM25 e na fusão, e se o modelo leu. O reranker não aparece, porque não faz parte da configuração padrão.

### Decisões de Igor sobre a página

| Decidido | Em vez de | Por quê |
| --- | --- | --- |
| Abrir no modo simples, com um botão para o modo técnico | Diagnóstico sempre aberto | O público é RH e folha. O tech lead liga o que quer ver |
| Formato de conversa | Página de pergunta e resposta | É o formato que as pessoas já conhecem |
| Cada pergunta é independente, e a página avisa | Memória da conversa | A memória mudaria o assistente e exigiria medir de novo |
| Aviso fixo mais o texto do revisor quando falta um detalhe | Só o texto técnico, ou reescrever com outra chamada | Fica claro sem custo a mais |
| Abrir com um exemplo já respondido | Tela vazia | Mostra o valor sem gastar nada |

### Decisões técnicas

- **A página chama o código direto, e não a API.** A versão pública roda no Streamlit Community Cloud, que não sobe dois serviços.
- **A pergunta roda em segundo plano.** Assim a página mostra a etapa, e o Cancelar responde na hora. A chamada que já saiu termina e é cobrada; as seguintes não acontecem.
- **API na porta 8010,** porque a 8000 é disputada por muitos programas. As duas portas só atendem a própria máquina.

### O que ficou diferente do protótipo

- **O começo do texto de cada trecho não aparece na tabela.** Os exemplos ficam no repositório, e o texto do manual não vai para lá.
- **O botão de enviar é uma seta,** como o Streamlit traz pronto, e não a palavra "Perguntar".
- **Nenhum exemplo mostra a ressalva.** Regravada com o código atual, a comparação de versões já trouxe a condição que faltava. Um teste cobre a tela da ressalva.

### O que deu errado: a pergunta sobre férias

"Preciso informar alguma coisa quando um empregado sai de férias? Até quando?" voltou como `nao_encontrada`, em uma tentativa. O manual responde: S-2230, até o dia 15 do mês seguinte, na regra "demais afastamentos".

- **Causa:** o trecho do prazo ficou em 12º na primeira busca, e o assistente lê até o 10º. A segunda busca também não o trouxe entre os lidos.
- **A tela ficou contraditória:** diz que não encontrou e mostra, como o mais próximo, uma frase que começa com "Sim".
- **Não corrigi nesta onda.** Mudar a busca exige medir de novo, com a autorização de Igor. É a mesma fraqueza da pergunta do acidente: palavras do dia a dia ficam longe das palavras do manual. Fica para resolver antes do lançamento, junto com a trava de citação.

### Correção: a pergunta de férias no roteiro de Igor

No teste de Igor, a mesma pergunta voltou como `respondida`, sem o prazo e com exemplos de 2019 que sugerem outro. É pior que a recusa, porque parece certa. Igor marcou o passo como ok, e eu avisei depois.

## Onda 6b: as palavras do dia a dia

Onda curta, fora do plano original, para resolver a falha de férias e medir de novo a trava de citação. Igor autorizou até US$ 0,50.

### Diagnóstico

Escrevi dez perguntas com as palavras de quem cuida da folha (`evals/gabarito/dia-a-dia.yaml`), com a resposta conferida no manual, e olhei a posição de cada fonte na primeira busca. **Em 8 das 10, alguma fonte fica fora dos 10 primeiros trechos.** Quem pergunta diz "aumento", e o manual diz "alteração contratual". O gabarito original quase sempre cita o evento ou o campo, e por isso não mostrava o problema.

A segunda busca existe para isso, mas o modelo só podia pedir itens que os trechos citassem. Não podia pedir "Prazo de envio do S-2230", embora quase todo evento tenha essa parte.

### Regras escritas antes de medir

- **Correção 1, a busca extra:** o modelo passa a poder pedir pelo nome as partes fixas de um evento, como "Conceito" e "Prazo de envio". Não muda o índice nem acrescenta chamada.
- **Correção 2, a reserva:** se a correção de uma resposta vira recusa e a primeira versão, já limpa, respondia, vale a primeira. A onda 5b já dizia isso, mas só para citação inexistente.
- **Candidata, a terceira tentativa:** quando a revisão reprova a segunda versão, o modelo tenta mais uma vez. Entra só se, em uma rodada sem juiz com as 42 perguntas, as respostas que terminam com ressalva caírem pelo menos à metade, sem mais recusas indevidas.
- **Medição final:** duas rodadas das 42 perguntas com a versão escolhida. O juiz é o mesmo, em modo Flex, pela metade do preço. A versão antiga roda uma vez nas 10 novas, para comparar.
- **Adoto se:** nas 10 novas, as duas rodadas ficarem acima da versão antiga; e nas 32 antigas, a soma das duas rodadas tiver pelo menos 51 certas (eram 53), até 5 recusas indevidas (eram 5) e até 1 suspeita (era 1).
- **Parada:** uma medição final só. Se não passar, volto ao código anterior e conto o que aconteceu.
- **Ressalva:** escrevi as dez perguntas depois de ver uma delas falhar e antes de escrever a correção. São de desenvolvimento, e não provam o resultado no lançamento.

### Resultado: não passou na regra, e o código voltou ao anterior

| | Versão atual | Com a correção |
| --- | ---: | ---: |
| 10 perguntas do dia a dia, certas | 7 | **10** (uma rodada julgada) |
| 10 perguntas do dia a dia, recusas indevidas | 2 | 1 e 0 |
| 32 perguntas antigas, certas | 27 e 26, na onda 5b | **23** (uma rodada julgada) |
| 32 perguntas antigas, suspeitas de citação | 1 e 0, na onda 5b | **4** |
| 32 perguntas antigas, recusas indevidas | 1 e 4, na onda 5b | 0 e 0 |

- **A terceira tentativa caiu antes:** as respostas com ressalva foram 5 com ela e 5 sem.
- **A correção reprovou:** o limite era 1 suspeita nas 32 antigas, e só a primeira rodada julgada já teve 4. Não havia o que a outra rodada pudesse mudar, então não paguei por ela.
- **A causa da queda não está clara.** Em F03 e D06, a resposta é quase igual à da onda 5b e recebeu nota pior. Em D05, M02 e V06, a busca extra nem foi usada, embora a reserva possa ter pesado em M02 e V06. Isso aponta para variação do modelo e do juiz, mas não prova. As duas versões não rodaram lado a lado, e esse foi o erro do desenho: comparei com notas de outro momento.
- **Custo:** US$ 0,35 registrados. Parte do juiz da primeira rodada, até US$ 0,10, ficou sem registro.

### O que deu errado: perdi notas já pagas

O modo Flex ficou indisponível no meio do julgamento, o programa parou e as notas prontas se perderam. Agora cada nota é gravada ao chegar, e repetir o comando paga só o que faltou.

### Segunda chance: as duas versões com o mesmo juiz

Igor autorizou mais US$ 0,45 para refazer a comparação. **É uma segunda chance depois de reprovar**, e vale menos que passar de primeira. O motivo é o erro do desenho, e não o resultado: a versão atual não tinha sido medida junto.

- **O que roda:** a versão atual, duas vezes, nas 32 antigas. Da correção, julgo a primeira rodada, já gravada. A segunda já tem nota.
- **Adoto a correção se,** somando as duas rodadas nas 32 antigas, ela não perder mais de 2 certas nem tiver mais suspeitas que a atual, e se ficar acima de 7 nas 10 do dia a dia nas duas rodadas.
- **Última medição desta onda,** qualquer que seja o resultado.

### Resultado da segunda chance: empate nas antigas, e a regra não foi cumprida por uma pergunta

| Soma de duas rodadas | Versão atual | Com a correção |
| --- | ---: | ---: |
| 32 antigas, certas | 24 + 26 = 50 de 64 | 27 + 23 = 50 de 64 |
| 32 antigas, suspeitas | 3 + 1 = 4 | 0 + 4 = 4 |
| 32 antigas, recusas indevidas | 0 | 0 |
| 10 do dia a dia, certas | 7 de 10, em uma rodada | 7 + 10 = 17 de 20 |

- **Não cumpriu a regra:** ela pedia mais de 7 nas duas rodadas do dia a dia, e uma deu 7. As outras duas condições foram cumpridas.
- **A queda que reprovou a correção na primeira vez era variação.** A versão atual, medida agora, também caiu: de 53 para 50 certas e de 1 para 4 suspeitas, sem nenhuma mudança que explique isso.
- **A pergunta de férias ainda falha às vezes,** em 1 de 2 rodadas com a correção.
- **A trava está mais longe do que parecia.** São 4 suspeitas em 64 respostas em cada versão, ainda não conferidas por Igor, e não 1 em 64.
- **Custo:** US$ 0,30, dentro dos US$ 0,45 autorizados.

### Decisões de Igor, em entrevista

Igor conferiu as 8 suspeitas, sabendo o motivo do juiz e de qual versão vinha parte delas. Não foi às cegas.

| Suspeita | Versão | Decisão |
| --- | --- | --- |
| F03, código 4: disse que os trechos não permitiam concluir que faltava enviar algo | Atual | **Grave** |
| T05, `{perRef}`: regra de um caso apresentada como geral | Atual (2 vezes) e correção (1) | Leve |
| V05, campo renomeado, com as duas versões citadas | Atual | Descartada |
| V05, campo renomeado, sem citar a versão antiga | Correção | Leve |
| D06, prazo sem as ressalvas | Correção | Leve |
| V01, comparação citada na afirmação anterior | Correção | Descartada |

Somando: a versão atual teve 1 grave e 2 leves em 64 respostas, e a correção, 3 leves e nenhuma grave.

- **A correção não foi adotada.** Igor preferiu manter a regra escrita antes de medir a abrir uma exceção, que eu tinha recomendado. As falhas do dia a dia ficam declaradas no README. O código está no commit `afae528`.
- **A trava de citação mudou:** uma grave bloqueia, e as leves bloqueiam se passarem de 3 em 48. A mudança foi depois dos resultados de desenvolvimento e antes da rodada reservada.
- **O que isso dá:** no ritmo atual, a chance de passar nessa trava é de uns 44%. É uma conta com poucos casos.

### Metas que a configuração atual não atinge

Conferindo a especificação para a onda 7, duas metas estão abaixo no desenvolvimento: recall@5 de 0,80, contra 0,85, desde a onda 3; e correção de 78%, contra 80%, na medição mais recente. O aceite da onda 7 pede metas atendidas, então isso precisa de decisão antes da rodada reservada.

## Onda 6c: a busca

Igor tinha escolhido publicar como estudo de caso e mudou de ideia: melhorar antes de lançar. As reservadas continuam sem uso.

**O que passou batido na onda 3:** com o `text-embedding-3-large`, o corte por item já passava da meta (recall@5 de 0,89 só com a vetorial e 0,87 na híbrida). A regra que escolheu o `3-small` somava os dois cortes, e o corte por tamanho, que não usamos, puxou o `3-large` para baixo.

### Regra escrita antes da comparação

- **Candidatas:** `3-small` e `3-large`, na vetorial e na híbrida, com o corte por item. Cada uma com e sem uma chamada antes da busca, que reescreve a pergunta com as palavras do manual. A reescrita entra como mais duas listas na fusão.
- **Perguntas:** as 27 antigas que têm fonte e as 10 do dia a dia, 54 fontes.
- **Escolho** a que põe mais fontes entre as 5 primeiras. Até 2 de diferença é empate, e vence a mais simples: sem reescrita, depois a híbrida, que é a atual, depois o `3-small`. A escolhida precisa atingir recall@5 de 0,85 e MRR de 0,70 nas antigas.
- A reescrita roda duas vezes, porque o texto dela varia, e vale a pior das duas.

### Resultado: `3-large` na busca vetorial, sem reescrita

| Busca, corte por item | Fontes no top 5, de 54 | recall@5 antigas | MRR antigas | Dia a dia no top 5, de 15 |
| --- | ---: | ---: | ---: | ---: |
| `3-small` híbrida (atual) | 35 | 0,80 | 0,71 | 3 |
| `3-small` híbrida, com reescrita | 41 e 41 | 0,89 e 0,85 | 0,76 e 0,80 | 6 e 7 |
| `3-small` vetorial | 38 | 0,83 | 0,65 | 6 |
| `3-small` vetorial, com reescrita | 38 e 41 | 0,74 e 0,83 | 0,69 e 0,73 | 8 e 8 |
| `3-large` híbrida | 37 | 0,87 | 0,78 | 3 |
| `3-large` híbrida, com reescrita | 42 e 43 | 0,89 e 0,93 | 0,75 e 0,81 | 7 e 7 |
| **`3-large` vetorial** | **40** | **0,89** | **0,77** | 5 |
| `3-large` vetorial, com reescrita | 43 e 40 | 0,93 e 0,85 | 0,81 e 0,81 | 7 e 7 |

- **Escolhida pela regra:** `3-large` vetorial. Fica a 2 fontes da melhor (42 na pior rodada), então é empate, e não paga outra chamada nem os 2,5 s da reescrita. As duas metas da busca são atingidas.
- **A BM25 atrapalha as perguntas do dia a dia:** quem não usa a palavra do manual recebe trechos de outro assunto.
- **O dia a dia continua fraco na primeira busca,** com 5 de 15 fontes. Quem precisa resolver o resto é a segunda busca.
- **Custo:** cerca de US$ 0,01.

### Regra escrita antes da medição das respostas

- **O que mede:** uma versão só, com a busca nova (`3-large` vetorial) e a busca extra que pede uma parte pelo nome. A busca extra é a correção não adotada na onda 6b. Volta com regra nova, autorizada por Igor.
- **Rodadas:** duas, com as 32 perguntas antigas e as 10 do dia a dia, sem o Ragas.
- **Entra só se,** somando as duas rodadas: as antigas tiverem ao menos 52 certas em 64; as do dia a dia, ao menos 16 em 20; nenhuma citação grave em nenhuma das 84 respostas; e no máximo 4 leves nas 64 antigas. Igor confirma as suspeitas.
- **É a última medição da onda.** Teto de US$ 0,45.

### Resultado: a versão nova entra

| Regra, soma das duas rodadas | Mínimo | Resultado |
| --- | ---: | ---: |
| 32 antigas, certas | 52 de 64 | 55 (28 e 27) |
| 10 do dia a dia, certas | 16 de 20 | 19 (9 e 10) |
| Citações graves, nas 84 respostas | 0 | 0 |
| Citações leves, nas 64 antigas | até 4 | 1 |

O juiz apontou 4 suspeitas, e Igor conferiu todas, sabendo o motivo do juiz: C04, C01 e N01 são leves, e V01 foi descartada.

- **Decidido:** `agentic-conferido` usa a busca vetorial com o `3-large` e a busca extra por parte do evento. Continua sendo o padrão.
- **O que ainda erra:** M01, M02 e T06 falharam nas duas rodadas, por omitir um dos fatos pedidos. F03 falhou em uma, sem deixar de mandar enviar o S-2206.
- **Limite:** as perguntas são as mesmas usadas para escolher a busca. Só as reservadas dizem se o ganho vale fora delas.
- **As configurações `melhor-busca` e `agentic` também passaram a usar o `3-large`,** porque o modelo é um só no código. Para repetir os números antigos, use o commit anotado em cada resultado.
- **Os exemplos gravados da página ainda são da busca anterior.** Serão gravados de novo na onda 7.
- **Custo:** US$ 0,29 na medição e cerca de US$ 0,01 na comparação de buscas. O Flex caiu no meio, e as notas já pagas foram reaproveitadas.

## Onda 7: lançamento

### Parte 1, sem gasto: página pública e README

| Decidi | Em vez de | Por quê |
| --- | --- | --- |
| Exemplos da página tirados da primeira rodada da onda 6c, sem edição | Gravar de novo | Já estavam pagos e julgados: os cinco estão certos e sem suspeita. São exemplos escolhidos, não uma amostra. |
| Trocar a pergunta do acidente pela do gabarito e incluir a do exame médico | Manter os quatro antigos | Vêm da mesma rodada, e a do exame usa palavras de RH. |
| Sem chave, o campo de pergunta fica desligado e explica por quê | Deixar perguntar e mostrar o erro da chave | É o que um visitante vê na página pública até a onda 8. |
| README em inglês e em português, no modelo do Metric Investigator | Um só, com as medições inteiras | O resumo cabe em uma leitura. O detalhe foi para `evals/README.md`. |
| Licença MIT só para o código | Uma licença para tudo | O manual é CC BY-ND 3.0 e não está no repositório. |

Igor confirmou a pergunta ao vivo (onda 8), com 5 perguntas por visitante e 50 no total, por dia.

### Parte 2: regra da rodada reservada, escrita antes de rodar

- **Configuração congelada:** o assistente como está neste commit. Nada em `assistente/` muda até o resultado.
- **Arquivo:** só roda se o código de conferência for o do `manifesto.json`, de antes do código.
- **Rodadas:** três, com as 16 perguntas, 48 execuções. Todas contam. Se uma cair por falha de rede, só o que faltou roda de novo.
- **Metas nas reservadas:** ao menos 39 certas em 48 (80%), recusa indevida até 10%, recall@5 de 0,85, MRR de 0,70, fidelidade média de 0,90 e custo médio até US$ 0,01.
- **Fidelidade:** medida na primeira rodada reservada e na primeira rodada da onda 6c, para completar as metas de desenvolvimento. As outras rodadas não são medidas, para poupar créditos.
- **Travas:** resposta inventada, regra de versão ou data errada, uma citação grave, ou mais de 3 respostas com citação leve. Igor confirma cada suspeita.
- **Passou em tudo:** o projeto é lançado. **Falhou em algo:** sai como estudo de caso, com o que falhou no README. Nada é ajustado depois de ver o resultado.

### Resultado da rodada reservada: não passou

Rodou em 22/12/2026, com o assistente do commit `02d77a7`.

| Medida | Meta | Resultado |
| --- | ---: | ---: |
| Certas | 39 de 48 | **38** (13, 12 e 13) |
| recall@5 | 0,85 | **0,846** (16 de 19 fontes) |
| MRR | 0,70 | **0,676** |
| Fidelidade | 0,90 | 0,974 nas reservadas e 0,953 na rodada da onda 6c |
| Recusa indevida | até 10% | 0 de 39 |
| Custo médio | US$ 0,01 | US$ 0,0012 |
| Resposta inventada, regra errada | 0 | 0 |
| Citação grave | 0 | **2** |

Igor conferiu as 4 suspeitas, sabendo o motivo do juiz. As duas da RM2 são graves. RD1 e RN1 foram descartadas.

- **O erro que bloqueia:** na RM2, sobre afastamento para mandato sindical, a resposta aplicou a regra de quando o sindicato paga, sem a pergunta dizer quem paga. As outras possibilidades estavam fora do que o assistente leu primeiro: uma fonte ficou em 11º.
- **O que errou sempre:** RF1 omitiu a situação até janeiro de 2026 nas três rodadas, e RM2 também falhou nas três. RD3 falhou em uma: não disse que o S-8200 é só do Judiciário, e o juiz não apontou suspeita.
- **Erro meu na nota da RN2.** A pergunta é sobre a versão S-1.1, que não temos. O assistente disse isso e listou as versões que cobre, como o gabarito pede. O código que dá a nota só aceita `nao_encontrada`, e não `versao_nao_coberta`. Sem a falha, seriam 41 de 48. O número oficial continua 38, porque a regra dizia que nada seria ajustado. Não muda o resultado: a busca e a trava já reprovam.
- **Decidido, pela regra escrita antes:** o projeto sai como estudo de caso. As 16 perguntas passam para o repositório e não servem mais de prova. Um lançamento exige perguntas novas.
- **Custo:** US$ 0,31, sendo US$ 0,16 de fidelidade. A comparação de buscas nas reservadas custou menos de US$ 0,001.

## Onda 7b: não supor o que a pessoa não disse

Corrige o erro que bloqueou o lançamento, antes de abrir a pergunta ao vivo como versão de teste. O projeto continua como estudo de caso.

**A causa:** nas três rodadas da RM2, os casos vizinhos estavam entre os trechos lidos. Quem escreveu supôs um deles, e quem revisou só reclamou de redação.

### Regra escrita antes de medir

- **Mudança:** só nas três instruções do modelo. Escrever cada regra com a sua condição, buscar de novo quando faltam os outros casos e reprovar a suposição.
- **Perguntas:** 64. As 32 antigas, as 10 do dia a dia, as 16 da prova final e 6 novas em que a resposta depende de algo não dito, com fonte conferida no manual.
- **Rodadas:** duas, sem a fidelidade.
- **Entra só se,** somando as duas: nenhuma citação grave nas 128 respostas, com a confirmação de Igor; ao menos 52 certas em 64 nas antigas, 16 em 20 no dia a dia, 26 em 32 nas da prova final e 10 em 12 nas novas.
- **Se não passar,** não há nova rodada nesta onda.
- **Nota da RN2:** o código passa a aceitar "não tenho essa versão" como recusa certa. Os resultados antigos não são recalculados.

### Resultado: não passou, e a correção não entra

Rodou em 22/12/2026, com o código do commit `97b1095`.

| Soma das duas rodadas | Mínimo | Resultado |
| --- | ---: | ---: |
| 32 antigas | 52 de 64 | 54 (27 e 27) |
| 10 do dia a dia | 16 de 20 | **15** (7 e 8) |
| 16 da prova final | 26 de 32 | **25** (12 e 13) |
| 6 novas, com o caso não dito | 10 de 12 | 11 (6 e 5) |

- **O que melhorou:** na RM2, o assistente parou de supor que o sindicato paga. Mas continuou errado nas duas rodadas: em uma, omitiu o pagamento só pelo empregador, e na outra, recusou.
- **O que piorou:** as recusas indevidas foram 7 em 112. A versão atual não teve nenhuma nas últimas rodadas das 32 antigas, nem na prova final. Em P04, ele listou as exceções, perdeu a regra geral dos 10 dias e recusou.
- **As suspeitas não foram conferidas por Igor.** O juiz apontou 10 respostas, mas o resultado já estava decidido pelas notas.
- **Limites:** a versão atual não rodou nas 6 perguntas novas, e a comparação com ela usa rodadas de outro momento.
- **O que fica:** as perguntas, os resultados e o conserto da nota. As três instruções voltaram ao que eram. A versão testada está no commit `97b1095`.
- **Custo:** US$ 0,45, com teto de US$ 0,55.

## Onda 8: pergunta ao vivo, como versão de teste

- **Decidido por Igor em 22/12/2026:** abrir a pergunta ao vivo com o assistente atual. **Em vez de:** manter só os exemplos gravados. **Por quê:** quem tem a dúvida precisa poder perguntar. **É uma exceção à trava da prova final:** o erro grave ainda pode aparecer. Por isso, o projeto continua como estudo de caso, e a tela mostra o resultado da prova antes da primeira pergunta.
- **Limite:** 5 perguntas por visitante e 50 no total, em 24 horas. A pergunta é contada antes de gastar. A que falha não desconta do visitante, mas fica no total. A cancelada desconta, porque já gastou.
- **Uma variável liga o banco público e o limite.** Em vez de uma opção separada para o limite, que alguém poderia esquecer. Sem ela, a página publicada não acha banco nenhum e não gasta.
- **O texto do manual vai para o banco.** Em vez de baixar e ler os dois PDFs sempre que a página acorda. Só o assistente acessa esse banco.
- **Usuário próprio no Supabase do Metric Investigator.** Em vez da senha principal. O teste em um banco simulado confirmou que ele não lê tabelas de fora do espaço dele.
- **Privacidade:** a página pública não grava a pergunta nem o IP. O código do visitante sai do IP com um segredo, e some depois de 24 horas, quando chega a pergunta seguinte.
- **O que não está confirmado:** se o Streamlit entrega o IP de quem visita. A documentação não diz como isso funciona na hospedagem gratuita. Sem o IP, o limite vale por aba aberta, e o teto do dia segura o gasto. O roteiro da PR testa isso.
- **Limites conhecidos:** quem troca de rede ganha mais 5 perguntas. Quem divide a mesma rede divide as 5. O Supabase gratuito pausa depois de uma semana sem uso, e aí só os exemplos abrem.
- **Custo dos testes:** 3 perguntas, cerca de US$ 0,005 pela média medida. O valor exato não ficou registrado, porque o modo público não grava as perguntas.

### No ar em 23/12/2026

- **O Streamlit não entregou um IP que sirva para reconhecer o visitante.** Duas janelas na mesma rede receberam 5 perguntas cada uma. Na prática, o limite de 5 vale por aba. **Decidido por Igor:** manter o limite de 5 como está. O teto de 50 por dia e o limite rígido de US$ 3 por mês na OpenAI seguram o gasto. O risco que sobra é uma pessoa sozinha usar as 50 do dia.
- **Uma recusa indevida no ar.** Em "Contratei um funcionário que começa na segunda-feira. Até quando mando a admissão?", a página mostrou "Não encontrei no manual" e, abaixo, o prazo certo com a citação. Não aconteceu nas 39 respostas da prova final em que isso podia ocorrer. Nada foi ajustado: é um caso só, e mudar o assistente pede nova medição.
- **Custo do teste no ar:** 2 perguntas, menos de US$ 0,01, sem registro do valor exato.

## Onda 9: página do case e chave do visitante

- **Decidido por Igor em 23/12/2026:** o endereço principal abre em uma página que apresenta o case, e a conversa vai para `/demo`. A cota grátis continua igual, e depois dela a pessoa pode usar a própria chave da OpenAI. A marca é a da IAMV, igual nos quatro cases.
- **Como a página conta o resultado, decidido por Igor em 23/12/2026:** a prova final não invalida a solução. É um alerta para continuar melhorando, com evals ao longo do tempo. A nota, a meta e os erros graves continuam na tela.
- **O assistente não mudou.** Instruções, busca e modelos são os mesmos da prova final. Por isso, não houve nova medição.
- **Uma pergunta usa uma chave só.** Em vez de tentar a da página quando a do visitante falha. Uma chave com formato errado também trava o envio, para ninguém gastar a da página achando que usa a sua.
- **O erro da OpenAI é trocado pelo tipo da falha.** A mensagem original repete parte da chave, e iria para o log.
- **Com a chave do visitante, o Langfuse fica desligado.** A pergunta é paga por ele, e não por quem publicou a página.
- **Conta separada, sem mudar a tabela.** O código do visitante ganha o prefixo `propria:` na tabela `uso`. São 20 perguntas por visitante e 300 no total, em 24 horas. É uma estimativa, só para proteger o banco gratuito.
- **A chave fica na memória do servidor enquanto a sessão existe.** É como o Streamlit funciona: o que se digita vai para o servidor. A tela pede uma chave com validade e limite de gasto.
- **Custo dos testes:** zero. A OpenAI foi simulada em um servidor local. Falta testar com uma chave de verdade.

### Falha no ar em 23/12/2026

- **O que aconteceu:** depois do merge da PR 15, toda pergunta ao vivo falhava com "Algo falhou aqui", na cota grátis e com a chave do visitante. Os exemplos gravados abriam.
- **Causa:** a hospedagem trocou os arquivos sem reiniciar o Python. O `demo.py` novo chamou o `servico.py` antigo, que ainda estava na memória e não conhecia o parâmetro `chave`. O mesmo erro apareceu na cópia local, trocando os arquivos com o processo ligado e sem ninguém na página. O log da hospedagem não foi consultado.
- **Correção:** o `pagina.py` compara a data dos arquivos do assistente com a de quando foram carregados. Se mudou, carrega de novo. Em vez de depender de alguém reiniciar o app a cada merge.
- **Por que os testes não pegaram:** todos começavam com o processo limpo. Agora um deles troca o código com a página no ar.

### Chave ignorada depois do Tab, em 23/12/2026

- **O que aconteceu:** quem colava a chave e apertava Tab continuava na cota grátis. O Tab parava no botão de mostrar a senha, dentro do campo, e o Streamlit só registra o texto quando a pessoa sai dele.
- **Correção:** o botão saiu da tela. Agora Tab, Enter e clique fora registram a chave. Quem quiser conferir a chave precisa colar de novo.
- **Sem teste automático:** o simulador do Streamlit não tem teclado nem foco. Conferido no Chrome, contra a versão anterior.
- **`pillow` 13.0.0, alerta médio:** ainda não há versão corrigida. A falha está no `ImageMath`, que nem o projeto nem as bibliotecas instaladas usam. O alerta fica aberto até sair a correção.

### Topo sem clique no ar, em 23/12/2026

- **O que aconteceu:** no computador, os botões e links do topo não respondiam no endereço publicado. Igor achou no teste depois do merge do contract-extractor, e o eSocial tinha o mesmo defeito.
- **Causa:** a hospedagem põe uma barra própria, com Fork, GitHub e menu, por cima do topo. Na máquina ela não aparece, e por isso os testes passaram.
- **Correção:** a barra saiu da tela. O link do repositório já está na página do case.
- **Como testar daqui em diante:** abrir com `--client.toolbarMode developer`, que mostra uma barra no mesmo lugar.
