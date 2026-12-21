# Etapa 2 — Desenho dos fluxos

21/12/2026. Etapa aprovada por Igor. Ainda sem escolher tecnologia.

**Recomendação:** construir um fluxo só, com peças que ligam e desligam. O RAG linear (A), o RAG com reranker (B) e o agentic RAG (C) são configurações dele. Os evals decidem qual vai para a demo. Minha aposta é a C, limitada a uma busca extra. Confiança moderada, até medir.

## O que o manual ensina sobre o desenho

Conferi estes pontos no texto das duas consolidações:

| O que existe no manual | O que isso pede do desenho |
| --- | --- |
| Quase todo evento segue os mesmos blocos: Conceito, Quem está obrigado, Prazo de envio, Pré-requisitos e Informações adicionais | Dá para cortar por estrutura, e não só por tamanho |
| Os itens são numerados (`S-2200`, item 10.4), mas a numeração recomeça a cada evento | "Item 10.4" sozinho não identifica nada. A citação precisa do evento |
| Um item remete a outro: o 1.6 do `S-2206` manda ler o 10.10 do `S-2200` | Às vezes a primeira busca só revela onde está a resposta |
| Campos mudam de nome: no item 10.9 do `S-2200`, `{qtdHorSem}` virou `{qtdHrsSem}` | A busca por termo exato precisa conviver com a busca por sentido |
| A versão nova traz regras diferentes para admissões antes e a partir de 16/12/2026 | **Versão do manual e data do fato são coisas diferentes.** Acertar a versão não basta |

O último ponto cria uma falha perigosa: citar o manual certo com a regra da data errada.

## Fluxo 1: indexação

Roda uma vez por versão do manual. É como preparar uma biblioteca: separar os livros, etiquetar cada ficha e montar dois catálogos.

```mermaid
flowchart TD
    pdf([PDFs oficiais<br/>2 versões]) --> coleta[Coleta<br/>baixa e confere o arquivo]
    coleta --> limpeza[Limpeza<br/>tira sumário e número de página<br/>junta frases partidas entre páginas]
    limpeza --> estrutura[Reconhece a estrutura<br/>evento, bloco e item]
    estrutura --> confere{Os itens batem<br/>com o sumário?}
    confere -->|Não| relatorio[Relatório de falhas<br/>para corrigir a leitura]
    relatorio -.-> estrutura
    confere -->|Sim| chunkA[Chunking A<br/>tamanho fixo]
    confere -->|Sim| chunkB[Chunking B<br/>por item do manual]
    chunkA --> etiqueta[Etiquetas<br/>arquivo, versão, evento,<br/>bloco, item, página, URL]
    chunkB --> etiqueta
    etiqueta --> vetor[(Índice vetorial<br/>busca por sentido)]
    etiqueta --> bm25[(Índice BM25<br/>busca por palavra)]
```

**Chunking** é cortar o texto em trechos.

| | A: tamanho fixo | B: por item |
| --- | --- | --- |
| Como corta | A cada tantas palavras, com sobreposição | Onde o item começa e termina. Item longo é dividido |
| Analogia | Cortar o livro com régua | Cortar o livro nos parágrafos |
| Ganho | Simples e serve para qualquer documento | O trecho carrega uma regra completa e a citação fica exata |
| Risco | Partir uma regra ao meio | Depende de a leitura do PDF acertar a estrutura |

No B, cada trecho leva um cabeçalho, como `S-2200 > Informações adicionais > 10.4`. Sem ele, o trecho não diz de que evento fala.

Para a comparação ser justa, os dois usam as mesmas etiquetas. Um trecho do A que cobre três itens recebe os três. O gabarito aponta para **item e frase do manual**, nunca para um chunk, e por isso vale para os dois.

## Fluxo 2: consulta

### Alternativa A: RAG linear

```mermaid
flowchart LR
    p([Pergunta]) --> b[Busca] --> t[Primeiros trechos] --> g[Escreve com citação<br/>ou recusa] --> r([Resposta])
```

- **Prós:** barato, rápido e fácil de depurar. É a linha de base.
- **Contras:** o que a busca errar, a resposta herda. Não segue remissões nem separa as versões em uma comparação.

### Alternativa B: RAG com reranker

```mermaid
flowchart LR
    p([Pergunta]) --> re[Reescrita<br/>e versão] --> v[Busca vetorial] & k[BM25]
    v --> f[Fusão<br/>RRF]
    k --> f
    f --> rr[Reranker] --> g[Escreve com citação<br/>ou recusa] --> c[Confere<br/>citações] --> r([Resposta])
```

- **Prós:** ataca os dois erros mais comuns, não achar o trecho e deixá-lo mal posicionado. O caminho é sempre o mesmo, com custo previsível.
- **Contras:** faz uma tentativa só. Se o trecho diz "veja o item 10.10", ninguém vai ler o 10.10.

### Alternativa C: agentic RAG com limite (recomendada)

É a B com uma pergunta a mais: "o que achei basta para responder?".

```mermaid
flowchart TD
    p([Pergunta]) --> entende[Entende e reescreve<br/>qual versão? é comparação?]
    entende -->|versão que não temos| fora([Avisa quais versões cobre])
    entende -->|uma versão| busca
    entende -->|comparação:<br/>uma busca por versão| busca
    subgraph busca [Busca híbrida]
        v[Vetorial<br/>por sentido]
        k[BM25<br/>por palavra]
    end
    busca --> f[Fusão RRF]
    f --> rr[Reranker<br/>relê os melhores candidatos]
    rr --> basta{O que achei<br/>basta?}
    basta -->|Falta algo<br/>e ainda não repetiu| nova[Nova busca<br/>segue a remissão ou muda os termos]
    nova --> busca
    basta -->|Não há evidência| recusa([Não encontrei no manual])
    basta -->|Sim| escreve[Escreve<br/>cada afirmação com citação]
    escreve --> confere{A citação existe<br/>e é da versão certa?}
    confere -->|Não, 1ª vez| escreve
    confere -->|Não, 2ª vez| recusa
    confere -->|Sim| r([Resposta com fontes])
```

- **Prós:** segue remissões, recupera uma busca ruim e recusa antes de escrever.
- **Contras:** mais chamadas, mais tempo e mais um ponto que pode errar. O juiz do "basta?" pode buscar à toa ou parar cedo.
- **Limite:** no máximo uma busca extra e uma reescrita da resposta. Sem limite, custo e tempo fogem do controle.

### Comparação

| | A: linear | B: reranker | C: agentic |
| --- | --- | --- | --- |
| Pergunta direta | Deve bastar | Deve bastar | Provável exagero |
| Termo exato | Depende da busca | Forte | Forte |
| Duas seções | Fraco | Médio | Forte |
| Diferença entre versões | Fraco | Médio | Forte |
| Custo e tempo | Menor | Médio | Maior e variável |

São hipóteses para os evals confirmarem ou derrubarem, não resultados.

## Um exemplo do começo ao fim

Pergunta: *"Alterei a jornada de um empregado em 20/12/2026. Que orientação sigo no S-2206?"*

```mermaid
sequenceDiagram
    actor P as Pessoa
    participant A as Assistente
    participant M as Manual (versão 13.2026)
    P->>A: Pergunta
    A->>M: Busca 1: S-2206, alteração de jornada
    M-->>A: S-2206, item 1.6
    Note over A: O item não dá a regra.<br/>A partir de 16/12, manda ler<br/>10.10 e 10.11 do S-2200
    A->>M: Busca 2: S-2200, itens 10.10 e 10.11
    M-->>A: As regras novas de jornada
    A-->>P: Resposta com as duas fontes
```

O RAG linear tende a parar no item 1.6 ou, pior, trazer o 10.4, que vale para admissões **anteriores** a 16/12/2026.

## Os conceitos difíceis

**Busca vetorial e BM25.** A vetorial é o bibliotecário que entende o assunto: você pede "demissão" e ele traz "desligamento". O BM25 é o índice remissivo: acha `{tpJornada}` na hora, mas não sabe que demissão e desligamento são parecidos. A busca híbrida consulta os dois.

**RRF, a fusão.** São dois jurados com escalas de nota incompatíveis. Em vez de somar notas, o RRF usa só a **posição** em cada lista: `1 / (60 + posição)`. O 60 é um valor usual, que impede o primeiro lugar de decidir tudo sozinho.

| Trecho | Posição na vetorial | Posição no BM25 | Soma | Final |
| --- | ---: | ---: | ---: | ---: |
| Y | 2º | 1º | 0,0325 | **1º** |
| X | 1º | 3º | 0,0323 | 2º |
| W | fora | 2º | 0,0161 | 3º |
| Z | 3º | fora | 0,0159 | 4º |

Quem aparece bem nas duas listas vence quem aparece em uma só.

**Reranker.** É uma seleção de emprego. A busca é a triagem de currículos: rápida, para muitos candidatos. O reranker é a entrevista: lenta, para os poucos que passaram.

- **Cross-encoder:** lê a pergunta e o trecho juntos. É a entrevista completa, precisa e mais lenta.
- **Late interaction:** resume cada **palavra** do trecho com antecedência e, na hora da pergunta, compara palavra com palavra. É a entrevista com ficha detalhada já preenchida. A busca vetorial comum guarda um resumo só para o trecho inteiro, e a late interaction guarda um por palavra. Ganha detalhe e ocupa mais espaço.

## Onde a busca errou?

Este é o centro do case. Cada etapa grava o que recebeu, o que devolveu e em que posição. Para uma pergunta do gabarito, isso aponta a etapa culpada:

```mermaid
flowchart TD
    i([Resposta errada]) --> q1{O trecho certo<br/>existe no índice?}
    q1 -->|Não| e1[Falha de leitura ou chunking]
    q1 -->|Sim| q2{Alguma busca<br/>o encontrou?}
    q2 -->|Não| e2[Falha de busca ou reescrita]
    q2 -->|Sim| q3{Sobreviveu à fusão<br/>e ao reranker?}
    q3 -->|Não| e3[Falha de ordenação]
    q3 -->|Sim| e4[Falha de resposta ou citação]
```

A página web mostra as posições em cada etapa. O diagnóstico da culpa só existe para as perguntas do gabarito, porque depende de saber o trecho certo.

## Recusa e citação

Há duas barreiras:

1. **Antes de escrever:** sem evidência suficiente, o assistente diz que não encontrou.
2. **Depois de escrever:** o código confere se cada citação aponta para um trecho recuperado, com item e versão corretos.

A segunda barreira prova que a fonte **existe**, não que ela **sustenta** a frase. Isso é medido nos evals de fidelidade. Nas alternativas A e B, a recusa fica a cargo de quem escreve.

## Decisões aprovadas

| Decisão | Escolha | Por quê |
| --- | --- | --- |
| Alternativa | Fluxo único configurável, com aposta na C | A matriz exige rodar as três. Se a C não ganhar, a demo usa a mais simples |
| Pergunta sem versão | Usar a mais recente e dizer isso na resposta | É o que quase todo mundo quer. Perguntar de volta cansaria |
| Pergunta em que a data do fato muda a regra e não foi dita | Mostrar as duas regras, cada uma com sua data | Escolher uma em silêncio seria responder errado com confiança |
| Notas Orientativas | Usar para montar o gabarito, fora do índice | Elas entregariam a lista de mudanças pronta. Quero testar se a busca acha as diferenças no manual |

## O ponto mais incerto

**Reconhecer evento, bloco e item no PDF.** Chunking B, citação e comparação entre versões dependem disso. Proponho que seja a prova de risco da primeira onda, com o sumário do próprio manual como conferência dos títulos. Os itens numerados não aparecem todos no sumário, então precisarão também de conferência por amostra.
