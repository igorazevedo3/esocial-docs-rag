"""As versões do manual que o assistente cobre, e como baixá-las do site oficial."""

import hashlib
import urllib.request
from dataclasses import dataclass
from pathlib import Path

PASTA = Path("dados")
_SITE = "https://www.gov.br/esocial/pt-br/documentacao-tecnica/manuais/"


@dataclass(frozen=True)
class Fonte:
    versao: str
    publicada_em: str
    url: str
    sha256: str

    @property
    def pdf(self) -> Path:
        return PASTA / self.url.rsplit("/", 1)[1]

    def link(self, pagina: int) -> str:
        return f"{self.url}#page={pagina}"


FONTES = {
    "05.2025": Fonte(
        "05.2025",
        "2025-08-29",
        _SITE + "mos-s-1-3-consolidada-ate-a-no-s-1-3-05-2025.pdf",
        "071ad08d6d7cb18a6d9ac351531c2ee10ee3cd16fa2a285ff1e52f82fecf5e4c",
    ),
    "13.2026": Fonte(
        "13.2026",
        "2026-12-02",
        _SITE + "mos-s-1-3-consolidada-ate-a-no-s-1-3-13-2026.pdf",
        "999d0cd0c246ca715aa4248f69a9bb6a9939c6f65950798cb937b9db8d767f62",
    ),
}
MAIS_RECENTE = "13.2026"


class PdfDiferente(Exception):
    """O PDF não é o mesmo que foi usado para escrever o gabarito."""


def conferir(fonte: Fonte, conteudo: bytes) -> None:
    achado = hashlib.sha256(conteudo).hexdigest()
    if achado != fonte.sha256:
        raise PdfDiferente(
            f"O PDF da versão {fonte.versao} mudou desde que o gabarito foi escrito.\n"
            f"Esperado: {fonte.sha256}\nRecebido: {achado}\nOrigem: {fonte.url}"
        )


def baixar(fonte: Fonte) -> bool:
    """Baixa o PDF, se ainda não existir. Devolve True quando baixou."""
    if fonte.pdf.exists():
        conferir(fonte, fonte.pdf.read_bytes())
        return False
    pedido = urllib.request.Request(fonte.url, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(pedido, timeout=60) as resposta:
        conteudo: bytes = resposta.read()
    conferir(fonte, conteudo)
    fonte.pdf.parent.mkdir(parents=True, exist_ok=True)
    fonte.pdf.write_bytes(conteudo)
    return True
