"""Regra CMDI001: injeção de comando (CWE 78). Contrato em docs/contrato_CMDI001.md.

Esta regra olha apenas o código analisado; não consulta rótulos, nomes de
arquivo nem IDs do OWASP Benchmark.
"""

from __future__ import annotations

from ..fluxo import ChamadaObservada, Valor
from .base import registrar
from .comum import RegraFluxo


class CMDI001(RegraFluxo):
    id = "CMDI001"
    cwe = 78
    nome = "Injeção de comando"
    versao = "0.1.0"
    motivo_achado = "Valor externo chega a um comando do sistema operacional."

    def alvos(self, chamada: ChamadaObservada, ctx: object) -> list[Valor] | None:
        e = chamada.expr
        if not chamada.args:
            return None
        if e.nome == "exec" and e.receptor is not None:
            return [chamada.args[0]]  # só o comando; envp e dir não
        if e.nome == "new ProcessBuilder":
            return list(chamada.args)
        if e.nome == "command" and e.receptor is not None:
            return list(chamada.args)
        return None


registrar(CMDI001())
