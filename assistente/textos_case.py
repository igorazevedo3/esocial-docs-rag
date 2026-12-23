"""Textos da apresentação do case. As seções são as mesmas em todos os cases da IAMV."""

from dataclasses import dataclass


@dataclass(frozen=True)
class Textos:
    outro: str
    outro_nome: str
    tipo: str
    titulo: str
    destaque: str
    chamada: str
    ver: str
    perguntar: str
    apoio: str
    prova: str
    traducao: str
    """Só em inglês: a pergunta do exemplo, que está em português."""
    fonte: str
    problema: tuple[str, str]
    solucao: tuple[str, str]
    resultado: str
    numeros: tuple[tuple[str, str], ...]
    limites: tuple[str, str]
    metodo: str
    avaliar: str
    valor: tuple[str, str]
    passos: tuple[str, ...]
    sem_resposta: str
    abrir: str
    engenharia: tuple[str, str]
    tecnico: str
    arquivos: tuple[tuple[str, str], ...]
    repositorio: str
    usar: str
    gratis: tuple[str, str, str]
    chave: tuple[str, str, str]
    maquina: tuple[str, str, str]
    guia: str
    papel: str
    site: str
    licenca: str


PT = Textos(
    outro="EN",
    outro_nome="en",
    tipo="Case de AI Engineering",
    titulo="435 páginas de manual.",
    destaque="Onde está a regra?",
    chamada="O eSocial Docs RAG é um assistente de IA que responde perguntas sobre o manual do eSocial. "
    "Ele mostra a frase exata e a página, e avisa quando o manual não traz a resposta.",
    ver="Ver uma resposta",
    perguntar="Fazer a minha pergunta",
    apoio="Os exemplos são gravados. Não precisa de cadastro nem de chave.",
    prova="Uma resposta, com a prova",
    traducao="",
    fonte="Execução real do assistente, gravada em {data}.",
    problema=(
        "O problema",
        "O eSocial é o sistema em que as empresas informam dados trabalhistas ao governo. O manual muda "
        "várias vezes por ano, e achar a regra certa, na versão certa, leva tempo. Um LLM sozinho pode "
        "inventar uma.",
    ),
    solucao=(
        "A solução",
        "O assistente busca no manual, escreve a resposta e cita a frase. O código confere se a frase "
        "existe, e uma segunda leitura confere se ela sustenta a resposta. Sem evidência, ele recusa.",
    ),
    resultado="Na prova final, acertou 38 de 48 respostas. A meta era 39, e os evals mostram o que melhorar.",
    numeros=(
        ("38/48", "respostas certas, em 16 perguntas guardadas até o fim"),
        ("0 de 39", "recusas indevidas, quando o manual tinha a resposta"),
        ("2", "citações com erro grave, o primeiro ponto a melhorar"),
        ("US$ 0,0012", "por pergunta, com tempo mediano de 7\u00a0s"),
    ),
    limites=(
        "Como ler esse resultado",
        "Ele não invalida a solução. É um alerta para continuar melhorando, com evals ao longo do tempo. Nos "
        "dois erros graves, o assistente tratou um caso particular como regra geral. A primeira correção já "
        "foi medida e ficou de fora, porque passou a recusar perguntas que deveria responder. São só 16 "
        "perguntas, feitas três vezes cada. Por enquanto, a pergunta ao vivo é uma versão de teste: "
        "confira a "
        "página do manual antes de agir.",
    ),
    metodo="Ver o método e as notas",
    avaliar="Como avaliar",
    valor=("Quero entender o valor", "Dois minutos, sem código"),
    passos=(
        "Abra a demo e leia a resposta gravada.",
        "Abra o link da citação e confira a frase no manual.",
        "Veja outros exemplos, no fim da página.",
    ),
    sem_resposta="Ver uma pergunta que o manual não responde",
    abrir="Abrir a demo",
    engenharia=("Quero avaliar a engenharia", "Código, medição e decisões"),
    tecnico="Demo com o modo técnico aberto",
    arquivos=(
        ("assistente/responder.py", "Fluxo da resposta, em LangGraph"),
        ("evals/README.md", "Evals, com 16 perguntas guardadas até o fim"),
        ("docs/decisoes.md", "Registro de decisões e do que deu errado"),
    ),
    repositorio="Abrir o repositório",
    usar="Como usar",
    gratis=(
        "De graça, na demo",
        "Até {por_visitante} perguntas por visitante e {por_dia} no total, a cada 24 horas.",
        "Fazer a minha pergunta",
    ),
    chave=(
        "Com a sua chave da OpenAI",
        "Para continuar depois da cota grátis. Custa cerca de US$ 0,001 por pergunta, na sua conta. "
        "A chave não é gravada.",
        "Usar a minha chave",
    ),
    maquina=(
        "Na sua máquina",
        "Clone o projeto e rode com Docker. Indexar o manual custa cerca de US$ 0,18, uma vez. O guia "
        "também diz o que mudar para usar outro documento.",
        "Ver o passo a passo",
    ),
    guia="README.pt.md#rode-na-sua-máquina",
    papel="Definição do produto, decisões e direção do agente que escreveu o código.",
    site="Site da IAMV",
    licenca="Código aberto sob licença MIT. Projeto independente, sem vínculo com o governo.",
)

EN = Textos(
    outro="PT",
    outro_nome="pt",
    tipo="AI engineering case",
    titulo="A 435-page manual.",
    destaque="Where is the rule?",
    chamada="eSocial Docs RAG is an AI assistant that answers questions about the manual of eSocial, the "
    "Brazilian payroll reporting system. It shows the exact sentence and page, and says when the manual "
    "has no answer.",
    ver="See an answer",
    perguntar="Ask my own question",
    apoio="The examples are recorded. No sign-up, no key. The demo is in Portuguese, like the manual.",
    prova="An answer, with its proof",
    traducao="By when do I have to report a work accident?",
    fonte="A real run of the assistant, recorded on {data}.",
    problema=(
        "The problem",
        "eSocial is how Brazilian companies report payroll data to the government. Its manual changes "
        "several times a year, and finding the right rule, in the right version, takes time. An LLM on its "
        "own can make one up.",
    ),
    solucao=(
        "The solution",
        "The assistant searches the manual, writes the answer and quotes the sentence. Code checks that the "
        "sentence exists, and a second reading checks that it supports the answer. Without evidence, it "
        "refuses.",
    ),
    resultado="In the final test, it got 38 of 48 answers right. The bar was 39, and evals "
    "show what to improve.",
    numeros=(
        ("38/48", "right answers, on 16 questions held back until the end"),
        ("0 of 39", "wrongful refusals, when the manual had the answer"),
        ("2", "serious citation errors, the first thing to improve"),
        ("US$0.0012", "per question, with a median time of 7\u00a0s"),
    ),
    limites=(
        "How to read this result",
        "It does not invalidate the solution. It is a warning to keep improving, with evals over time. "
        "In both "
        "serious errors, the assistant treated a special case as a general rule. The first fix was measured "
        "and left out, because it started refusing questions it should answer. There are only 16 questions, "
        "asked three times each. For now, live questions are a test version: check the manual page before "
        "acting.",
    ),
    metodo="See the method and the scores (in Portuguese)",
    avaliar="How to review",
    valor=("I want to see the value", "Two minutes, no code"),
    passos=(
        "Open the demo and read the recorded answer.",
        "Open the citation link and check the sentence in the manual.",
        "See other examples, at the end of the page.",
    ),
    sem_resposta="See a question the manual does not answer",
    abrir="Open the demo",
    engenharia=("I want to review the engineering", "Code, measurement and decisions"),
    tecnico="Demo with technical mode on",
    arquivos=(
        ("assistente/responder.py", "The answer flow, in LangGraph"),
        ("evals/README.md", "Evals, with 16 questions held back until the end"),
        ("docs/decisoes.md", "Log of decisions and of what went wrong"),
    ),
    repositorio="Open the repository",
    usar="How to use",
    gratis=(
        "Free, on the demo",
        "Up to {por_visitante} questions per visitor and {por_dia} in total, every 24 hours.",
        "Ask my own question",
    ),
    chave=(
        "With your OpenAI key",
        "To continue after the free questions. It costs about US$0.001 per question, on your account. The "
        "key is not stored.",
        "Use my key",
    ),
    maquina=(
        "On your machine",
        "Clone the project and run it with Docker. Indexing the manual costs about US$0.18, once. The guide "
        "also says what to change to use another document.",
        "See the steps",
    ),
    guia="README.md#run-it-on-your-machine",
    papel="Product definition, decisions and direction of the agent that wrote the code.",
    site="IAMV website",
    licenca="Open source under the MIT license. Independent project, not linked to the government.",
)

TEXTOS = {"pt": PT, "en": EN}
