"""Regra XPATH001: injeção XPath (CWE 643). Contrato em docs/contrato_XPATH001.md.

Esta regra olha apenas o código analisado; não consulta rótulos, nomes de
arquivo nem IDs do OWASP Benchmark.
"""

from __future__ import annotations

from ..fluxo import ChamadaObservada, Valor
from .base import registrar
from .comum import RegraFluxo


class XPATH001(RegraFluxo):
    id = "XPATH001"
    cwe = 643
    nome = "Injeção XPath"
    versao = "0.1.0"
    motivo_achado = "Valor externo chega à expressão XPath."

    def alvos(self, chamada: ChamadaObservada, ctx: object) -> list[Valor] | None:
        e = chamada.expr
        if e.nome in ("evaluate", "compile") and e.receptor is not None and chamada.args:
            return [chamada.args[0]]
        return None


registrar(XPATH001())
