"""Cache local das respostas da IA (issue #55): o mesmo pedido não gasta outra requisição.

Chave = SHA-256 do modelo e do prompt. Como o prompt v2 só depende dos achados e do código (não tem data nem ID
de execução), analisar o mesmo código de novo, por exemplo depois de um F5 na interface, gera o mesmo prompt e
reaproveita a resposta gravada. Só respostas no formato válido são guardadas (falhas e lixo não).

Privacidade: o arquivo guarda a resposta da IA, que pode conter trechos do código. Fica em resultados/tmp/,
fora do Git. Para limpar, apague a pasta.
"""

from __future__ import annotations

import hashlib
import os
from collections.abc import Callable
from pathlib import Path

from pydantic import ValidationError

from .schemas import RespostaIA

PASTA_PADRAO = Path("resultados/tmp/cache_ia")  # LLM_CACHE_DIR no .env troca a pasta


def chave(modelo: str, prompt: str) -> str:
    return hashlib.sha256(f"{modelo}\n{prompt}".encode("utf-8")).hexdigest()


def com_cache(cliente: Callable[[str], str], modelo: str, pasta: Path | None = None) -> Callable[[str], str]:
    """Envolve um cliente (prompt -> JSON). Depois de cada chamada, `.do_cache` diz se a resposta veio do disco."""
    pasta = pasta or Path(os.environ.get("LLM_CACHE_DIR") or PASTA_PADRAO)

    def chamar(prompt: str) -> str:
        arquivo = pasta / f"{chave(modelo, prompt)}.json"
        if arquivo.exists():
            chamar.do_cache = True
            return arquivo.read_text(encoding="utf-8")
        chamar.do_cache = False
        bruta = cliente(prompt)
        try:
            RespostaIA.model_validate_json(bruta)
        except (ValidationError, ValueError):
            return bruta  # fora do formato: não guarda (o interpretador registra a falha)
        pasta.mkdir(parents=True, exist_ok=True)
        arquivo.write_text(bruta, encoding="utf-8")
        return bruta

    chamar.do_cache = False
    return chamar
