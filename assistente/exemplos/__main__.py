import json

from assistente.exemplos import PASTA, PERGUNTAS
from assistente.servico import responder

for nome, pergunta in PERGUNTAS.items():
    execucao = responder(pergunta)
    if execucao["erro"]:
        raise SystemExit(f"{nome}: {execucao['erro']}")
    texto = json.dumps(execucao, ensure_ascii=False, indent=1)
    (PASTA / f"{nome}.json").write_text(texto + "\n", encoding="utf-8")
    print(f"{nome}: {execucao['resposta']['situacao']}, US$ {execucao['custo_usd']:.5f}")
