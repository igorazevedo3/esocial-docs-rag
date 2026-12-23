# eSocial Docs RAG

[Leia em português](README.pt.md) · **[See the case](https://esocial-docs-rag.streamlit.app/?lang=en)** · [Open the demo](https://esocial-docs-rag.streamlit.app/demo)

**An assistant that answers questions about a 435-page Brazilian government manual, quotes the exact sentence and page, and says when the manual has no answer. On 16 questions kept aside until the end, it got 38 of 48 runs right and missed the release bar I had set. This is a case study, not a released product.**

- **Problem.** eSocial is how Brazilian companies report payroll data to the government. Its manual has over 400 pages and changes several times a year. Finding the right rule, in the right version, takes time, and an LLM on its own can make one up.
- **Solution.** The assistant searches the manual, answers with the quoted sentence and a link to the page, and refuses when it finds no evidence.
- **What makes it different.** Search and answer are measured separately, so each error has an address. Code checks that every quote exists in the manual.
- **Results.** In the final test, it never refused a question the manual answers, and never made up an answer when there was none. Each question costs about US$0.001 and takes 7 seconds (median).
- **Why it was not released.** Twice, it presented a rule that only applies in one situation as if it were always valid. One such error is enough to block the release.

| You want to | Start here |
|---|---|
| Understand the value, with no code | [Case page](https://esocial-docs-rag.streamlit.app/?lang=en), then the [recorded examples](https://esocial-docs-rag.streamlit.app/demo) |
| Review the engineering | [Technical mode](https://esocial-docs-rag.streamlit.app/demo?tecnico=1), [answer flow](assistente/responder.py), [evals](evals/README.md) and [decision log](docs/decisoes.md) |
| Ask your own question | [Live demo](https://esocial-docs-rag.streamlit.app/demo?nova=1): 5 free questions a day, then [your own OpenAI key](#your-own-openai-key) |
| Clone and adapt | [Run it on your machine](#run-it-on-your-machine), [use another document](#use-another-document) and [change the brand](#change-the-brand) |

![An answer with the quoted sentence, and technical mode showing where the search ranked each passage](docs/imagens/resposta.png)

The demo opens with recorded examples. Live questions are open as a **test version**: 5 free per visitor and 50 in total every 24 hours, or more with your own OpenAI key. If nobody has visited it for 12 hours, it asks you to wake it up with one click.

The case page is in both languages. The demo, the code, the docs and the pull requests are in Portuguese, like the manual.

## How it works

```mermaid
flowchart LR
    question([Question]) --> version[Picks the version<br/>of the manual<br/>code]
    version --> search[Searches<br/>by meaning]
    search --> enough{Is it<br/>enough?<br/>LLM}
    enough -->|No, 1st time| extra[Asks for a specific part<br/>LLM]
    extra --> search
    enough -->|Yes| write[Writes, with quotes<br/>LLM]
    write --> exists{Does the quote<br/>exist?<br/>code}
    exists --> supports{Does it support<br/>the claim?<br/>LLM}
    supports -->|Yes| answer([Answer with sources])
    exists -.->|No, 1st time| write
    supports -.->|No, 1st time| write
    supports -.->|No, twice| refuse([Not found in the manual])
```

- **Every quote is checked by code.** It must appear word for word in the manual, in the right version.
- **A second reading checks the meaning.** What fails goes back once. If it fails again, extra information is cut, and an answer that loses its main point becomes a refusal.
- **Versions never mix.** Some rules depend on the date of the event, so each version has its own index.
- **One extra search at most.** It can follow a reference or ask for a part by name, such as "Deadline of S-2230". A test guarantees the limit.

## Which search works best?

I compared ways of splitting and searching the manual, on 27 questions with 39 known sources:

| Search | Sources in the top 5 | recall@5 | MRR |
|---|---|---|---|
| Fixed-size chunks, by meaning | 24 | 0.67 | 0.58 |
| Fixed-size chunks, hybrid | 29 | 0.78 | 0.66 |
| Chunks by manual item, hybrid | 32 | 0.80 | 0.71 |
| The same, plus a local reranker (mLateOn) | 34 | 0.87 | 0.74 |
| **Chunks by item, by meaning, larger embedding** | **35** | **0.89** | **0.77** |

- **Splitting by the manual's own items beat fixed sizes.**
- **Keyword search (BM25) hurt everyday questions.** People do not use the manual's words.
- **The larger embedding replaced the reranker.** Indexing costs US$0.18 instead of US$0.03, and there is no local model to run.

The first four rows are in the [search report](docs/relatorios/onda-3-busca.md), and the last one is in both the report and the [later comparison](docs/decisoes.md).

## Is the answer right?

| Version | 32 questions | Everyday wording | Citations that do not support the claim |
|---|---|---|---|
| Fixed-size chunks, one search | 19 of 32 | not measured | – |
| Best search of the first round, one search | 20 of 32 | not measured | – |
| With the extra search | 27 of 32 | not measured | – |
| Before the last search change, two rounds | 50 of 64 | 7 of 10 | 1 serious and 2 minor |
| **Current, two rounds** | **55 of 64** | **19 of 20** | 1 minor, plus 2 in everyday questions |

### The final test

The 16 held-back questions ran three times, with the version frozen and the rule [published before the run](docs/decisoes.md):

| Measure | Bar | Result | |
|---|---|---|---|
| Right answers | 39 of 48 | 38 | Missed |
| recall@5 | 0.85 | 0.846 | Missed |
| MRR | 0.70 | 0.68 | Missed |
| Faithfulness (Ragas, one round) | 0.90 | 0.97 | Met |
| Wrongful refusals | up to 10% | 0 of 39 | Met |
| Cost per question | US$0.01 | US$0.0012 | Met |
| Serious citation errors | 0 | 2 | **Blocks the release** |

Three of the ten wrong answers were a mistake in my grading code: the assistant correctly said it does not have that version of the manual. Without it, the score would be 41 of 48. I kept the official number, because the rule was set before the run, and the other misses would block the release anyway.

A stronger LLM grades the answers, and I check every suspicious citation myself. A serious one could lead someone to do something wrong.

**Read with care:** the 32 and the everyday questions were also used to choose the version, all sets are small, and scores move a few points between rounds. The method, all numbers and the raw files are in [evals/README.md](evals/README.md), in Portuguese.

## From zero to production

I defined the product, made the decisions and directed a coding agent. It wrote the code, using Claude Code. Each delivery moved forward only after my own test and my merge.

| Stage | What happened | Where to look |
|---|---|---|
| **1. Problem and design** | Goals, targets and release locks written before the code | [Expectations](docs/01-expectativas.md), [design](docs/02-desenho.md), [specification](docs/especificacao.md) |
| **2. Risk check** | Can a PDF be read well enough to quote item and page? | [PR 1](https://github.com/igorazevedo3/esocial-docs-rag/pull/1) |
| **3. Search** | Index, hybrid search and a comparison of 10 configurations | [PR 2](https://github.com/igorazevedo3/esocial-docs-rag/pull/2), [PR 3](https://github.com/igorazevedo3/esocial-docs-rag/pull/3) |
| **4. Answer** | Checked quotes, then the extra search and the LLM judge | [PR 4](https://github.com/igorazevedo3/esocial-docs-rag/pull/4), [PR 5](https://github.com/igorazevedo3/esocial-docs-rag/pull/5) |
| **5. Citation fix** | I confirmed quotes that did not support the claim, so a second reading was added | [PR 6](https://github.com/igorazevedo3/esocial-docs-rag/pull/6) |
| **6. Page and API** | Built from a prototype I approved first | [PR 7](https://github.com/igorazevedo3/esocial-docs-rag/pull/7) |
| **7. Everyday words** | A first fix missed its bar and was not adopted. A new search passed | [PR 8](https://github.com/igorazevedo3/esocial-docs-rag/pull/8), [PR 9](https://github.com/igorazevedo3/esocial-docs-rag/pull/9) |
| **8. Final test** | The held-back questions ran once. The bar was missed, and the project became a case study | [Decision log](docs/decisoes.md) |
| **9. Live questions** | A fix for the error that blocked the release missed its bar. Live questions opened anyway, as a test, with a warning and a limit | [PR 12](https://github.com/igorazevedo3/esocial-docs-rag/pull/12), [Decision log](docs/decisoes.md) |

### The decisions that shaped the product

| I chose | Instead of | Why |
|---|---|---|
| A simple page for HR, with a technical mode | The search diagnosis always open | The person with the question comes first. Reviewers are one click away |
| Keeping the approval rule when a fix missed it by one question | An exception, as the coding agent recommended | A rule that bends after the result proves nothing |
| Locks besides averages: invented answers and serious citation errors block the release | Only an average score | One confident wrong answer can cost more than a refusal |
| Improving the search before the final test | Publishing with targets missed | Two targets were below the bar |
| Opening live questions as a test, with the exam result on screen | Keeping only recorded examples | People with a question need to be able to ask it, knowing the answer can be wrong |
| After the free questions, the visitor's own key | Raising the free limit | Whoever wants more can continue, and my spending stays capped |
| Publishing as a case study | Lowering the bar after the result | The bar exists for this moment |

### What went wrong and changed the path

- **The better embedding was rejected at first.** The selection rule added up two ways of splitting the manual, and the one we do not use pulled it down. The data had been there since the third delivery.
- **The answer key was too easy.** Its questions often named the event or field. My own test, in everyday words, exposed the gap.
- **The judge and I disagreed because of the screen.** Agreement was 11, 10 and then 15 of 15, once the page asked about one fact at a time.
- **A fair comparison needs the same moment.** Between two measurements, the same version dropped from 53 to 50 right answers with no change that explains it.
- **Evals used up API credits without warning.** I complained, and now every paid run needs an estimate and my approval first.

The [decision log](docs/decisoes.md) has the full list, in Portuguese.

## Your own OpenAI key

After the free questions, the demo accepts your key. A question costs about US$0.001, on your account.

- **It is not stored.** The key stays in the memory of your session, on the demo server, and is gone when you reload. It is not written to the database, the logs or Langfuse. [Tests](tests/test_banco.py) check this.
- **It is never swapped.** A question that starts with your key only uses your key. If it fails, the page's key does not step in.
- **Create a key just for this,** with a [short expiration and a spend limit](https://help.openai.com/en/articles/5112595-best-practices-for-api-key-safety), and revoke it afterwards. If you would rather not send a key to someone else's server, run the project on your machine.

## Run it on your machine

You need Docker and an [OpenAI key](https://platform.openai.com/api-keys) with credit. Indexing costs about US$0.18, once.

```bash
git clone https://github.com/igorazevedo3/esocial-docs-rag.git
cd esocial-docs-rag
cp .env.example .env    # fill in OPENAI_API_KEY
docker compose up       # downloads the manual, starts the database and indexes
```

- **Page:** http://localhost:8501, with the demo at http://localhost:8501/demo. The recorded examples open without a key.
- **API:** http://localhost:8010/docs
- **Terminal:** `docker compose run --rm app perguntar "Até quando comunico um acidente de trabalho?"`

**Privacy:** questions are sent to OpenAI. Do not include personal data. The public page stores neither the question nor the IP address. It keeps only a visitor code, used for the limit and deleted after 24 hours, when the next question arrives.

**To publish your own copy:** follow part 2 of [.env.example](.env.example), in Portuguese. It prepares Supabase, copies the index and turns the question limit on.

## Use another document

The project was built for this manual, so another document needs code changes, not only a new file:

| What | Where |
|---|---|
| Address, date and hash of each PDF | `assistente/fontes.py`, plus the versions listed in `responder.py` and `api.py` |
| How titles and items are recognized | `assistente/itens.py`. It is the largest change: it follows the layout of this manual |
| How a question names a version | `assistente/versao.py` |
| Instructions to the LLM | top of `assistente/responder.py` |
| Recorded examples | `assistente/exemplos/` |
| Questions with a known answer | `evals/gabarito/`. Without them, there is no way to know if it works |

## Change the brand

| What | Where |
|---|---|
| Name, signature and links | `assistente/marca.py` |
| Colors and fonts | `.streamlit/config.toml`, top of `assistente/case.css` and the style in `demo.py` |
| Logo | `assistente/logo-iamv.png` |
| Case page text | `assistente/textos_case.py` |

## Stack

| Part | Built with |
|---|---|
| Answer | LangGraph, OpenAI `gpt-6-luna` |
| Search | Postgres with pgvector, `text-embedding-3-large`. BM25 and local rerankers for comparison |
| Reading the PDF | pdfplumber |
| Page and API | Streamlit, FastAPI |
| Evals | LLM judge `gpt-6.1-terra`, Ragas, human review |
| Hosting | Streamlit Community Cloud, Supabase |
| Observability | Langfuse, optional |

```text
assistente/  reading, search, answer, API and recorded examples
pagina.py    entry point. case.py is the case page, and demo.py, the conversation
evals/       questions, scores and results
docs/        design, specification, plan and decisions
scripts/     verify.sh: lint, types and tests, without calling the LLM. supabase.sql: prepares the public database
```

## Limitations

- **It can turn a special case into a general rule.** This is the error that blocked the release. [A fix was tested](docs/decisoes.md) and not adopted: it stopped the assumption, but the assistant started refusing questions it should answer.
- **It can be wrong.** Check the manual before acting. This is an independent project, not an official channel.
- **It covers two versions of the manual,** 05.2025 and 13.2026, and does not cover laws or fines.
- **Each question stands alone.** It does not remember the previous one.
- **It sometimes leaves out one of the facts asked for.** Three questions failed in both rounds for this reason.
- **Tested only in Chrome.** It has not been tested with users yet.

## Contributing

Forks and pull requests are welcome: see [CONTRIBUTING.md](CONTRIBUTING.md). To report a security problem in private, see [SECURITY.md](SECURITY.md).

## License

Code under [MIT](LICENSE). The IAMV Consulting name and logo are not included: replace them in your copy.

Made by [Igor Vaz](https://www.linkedin.com/in/igor-vaz/) · [IAMV Consulting](https://lp.iamv-consulting.com.br/).

The manual is published by the [Brazilian government](https://www.gov.br/esocial/pt-br/documentacao-tecnica) under CC BY-ND 3.0. This repository does not redistribute it. It only quotes short passages, with the source.
