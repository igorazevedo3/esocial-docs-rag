# Security

[Em português](#segurança)

**Found a security problem? [Report it privately](https://github.com/igorazevedo3/esocial-docs-rag/security/advisories/new). Please do not open an issue or a pull request about it.**

## What to include

- What someone could do with the problem.
- The steps to reproduce it, on your own copy if possible.
- The file or address where it happens.

**Never send a real key, password or personal data.** If one of your keys leaked, revoke it at the provider first.

## What matters most here

- An OpenAI key that shows up on screen, in the log, in the database or in another person's session.
- One visitor reading or changing what belongs to another.
- A way to spend the owner's key beyond the published limits.
- A secret in the code or in the Git history.

A wrong answer from the AI is not a security problem. Open an [issue](https://github.com/igorazevedo3/esocial-docs-rag/issues) for it.

## Ground rules

- Test on your own copy. On the [published demo](https://esocial-docs-rag.streamlit.app), do not run load tests or automated scans.
- Only the `main` branch and the published demo get fixes.
- This is a one-person project: there is no response deadline and no reward. If you want, you get credit in the published advisory.

---

# Segurança

**Achou um problema de segurança? [Avise em particular](https://github.com/igorazevedo3/esocial-docs-rag/security/advisories/new). Não abra issue nem pull request sobre ele.**

## O que contar

- O que alguém consegue fazer com o problema.
- Os passos para reproduzir, de preferência na sua cópia.
- O arquivo ou o endereço onde acontece.

**Nunca envie chave, senha ou dado pessoal de verdade.** Se uma chave sua vazou, revogue primeiro no provedor.

## O que mais importa aqui

- Uma chave da OpenAI que aparece na tela, no log, no banco ou na sessão de outra pessoa.
- Um visitante que lê ou altera o que é de outro.
- Um jeito de gastar a chave do dono além dos limites publicados.
- Um segredo no código ou no histórico do Git.

Resposta errada da IA não é problema de segurança. Para isso, abra uma [issue](https://github.com/igorazevedo3/esocial-docs-rag/issues).

## Regras

- Teste na sua cópia. Na [demo publicada](https://esocial-docs-rag.streamlit.app), não faça teste de carga nem varredura automática.
- Só a branch `main` e a demo publicada recebem correção.
- O projeto é de uma pessoa só: não há prazo de resposta nem recompensa. Se você quiser, o seu crédito entra no aviso publicado.
