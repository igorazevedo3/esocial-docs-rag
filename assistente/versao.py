"""Descobre de qual versão do manual a pergunta fala. É uma regra de texto: grátis, rápida e testável."""

import re
from dataclasses import dataclass

from assistente.fontes import FONTES, MAIS_RECENTE

_NUMERO = r"\d{1,2}[./]20\d{2}"
# "06/2026" sozinho é uma competência. Só vira versão depois de uma palavra como "versão" ou "NO".
_CITADAS = re.compile(
    rf"(?:(?i:\bvers(?:ão|ões|ao|oes)|\bnotas? orientativas?|\bmanual|\bMOS)|\bNO)"
    rf"(?:\s+(?:do|da|de|a|o|até|MOS|NO|S-1\.3))*\s+"
    rf"({_NUMERO}(?:\s*(?:,|\be\b|\bou\b|\bpara\b|\bcom\b|\ba\b|\bà\b|\bversão\b)\s*|{_NUMERO})*)"
)
_LEIAUTE = re.compile(r"\b(?:S-1\.\d|(?i:vers(?:ão|ao)) \d\.\d)\b")


_COMPARACAO = re.compile(
    r"\b(cada|entre( as)?|(n?as )?duas|ambas( as)?|todas as) vers(ão|ões)\b", re.IGNORECASE
)


@dataclass(frozen=True)
class Escolha:
    versoes: tuple[str, ...]
    """Vazia quando a pergunta cita uma versão que o assistente não tem."""
    aviso: str


def _cobertas() -> str:
    return " e ".join(FONTES)


def citadas(pergunta: str) -> list[str]:
    achadas = [n for m in _CITADAS.finditer(pergunta) for n in re.findall(_NUMERO, m[1])]
    achadas += [v for v in FONTES if re.search(rf"(?<![\d./]){re.escape(v)}(?!\d)", pergunta)]
    achadas = [n.replace("/", ".").zfill(7) for n in achadas]
    achadas += [m.split()[-1] for m in _LEIAUTE.findall(pergunta) if m != "S-1.3"]
    return list(dict.fromkeys(achadas))


def escolher(pergunta: str, pedida: str | None = None, comparar: bool = False) -> Escolha:
    """`comparar` permite usar mais de uma versão. Só o fluxo agentic sabe fazer isso."""
    if pedida:
        return Escolha((pedida,), f"Respondi pela versão {pedida}, como pedido.")
    versoes = citadas(pergunta)
    fora = [v for v in versoes if v not in FONTES]
    if fora:
        return Escolha((), f"Não tenho a versão {' nem a '.join(fora)}. Cubro o MOS S-1.3, {_cobertas()}.")
    if len(versoes) > 1 or (not versoes and _COMPARACAO.search(pergunta)):
        if comparar:
            return Escolha(tuple(FONTES), f"Comparei as versões {_cobertas()}.")
        return Escolha(
            (MAIS_RECENTE,),
            f"A pergunta cita mais de uma versão. Esta configuração não compara: usei só a {MAIS_RECENTE}.",
        )
    if versoes:
        return Escolha((versoes[0],), f"Respondi pela versão {versoes[0]}, citada na pergunta.")
    dia = "/".join(reversed(FONTES[MAIS_RECENTE].publicada_em.split("-")))
    return Escolha((MAIS_RECENTE,), f"Respondi pela versão mais recente, {MAIS_RECENTE}, publicada em {dia}.")
