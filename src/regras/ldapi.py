"""Regra LDAPI001: injeção LDAP (CWE 90). Contrato em docs/contrato_LDAPI001.md.

Esta regra olha apenas o código analisado; não consulta rótulos, nomes de
arquivo nem IDs do OWASP Benchmark.
"""

from __future__ import annotations

from ..fluxo import ChamadaObservada, Valor
from .base import registrar
from .comum import RegraFluxo


class LDAPI001(RegraFluxo):
    id = "LDAPI001"
    cwe = 90
    nome = "Injeção LDAP"
    versao = "0.1.0"
    motivo_achado = "Valor externo chega ao nome base ou ao filtro de uma busca LDAP."

    def alvos(self, chamada: ChamadaObservada, ctx: object) -> list[Valor] | None:
        e = chamada.expr
        if e.nome == "search" and e.receptor is not None and len(chamada.args) >= 2:
            return list(chamada.args[:2])  # nome base e filtro; o vetor de argumentos não
        return None


registrar(LDAPI001())
