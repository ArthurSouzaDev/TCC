"""Regra TRUST001: violação de limite de confiança (CWE 501). Contrato em docs/contrato_TRUST001.md.

Esta regra olha apenas o código analisado; não consulta rótulos, nomes de
arquivo nem IDs do OWASP Benchmark.
"""

from __future__ import annotations

from ..fluxo import ChamadaObservada, Valor
from ..parser_java import Metodo
from .base import registrar
from .comum import RegraFluxo


class TRUST001(RegraFluxo):
    id = "TRUST001"
    cwe = 501
    nome = "Violação de limite de confiança"
    versao = "0.1.0"
    motivo_achado = "Valor externo é gravado na sessão HTTP."

    def contexto(self, metodo: Metodo) -> set[str]:
        """Variáveis locais que receberam `...getSession(...)`."""
        sessoes: set[str] = set()
        for ins in metodo.instrucoes:
            if ins.tipo == "atribuicao":
                if ins.expr.tipo == "chamada" and ins.expr.nome == "getSession":
                    sessoes.add(ins.alvo)
                else:
                    sessoes.discard(ins.alvo)
        return sessoes

    def alvos(self, chamada: ChamadaObservada, ctx: object) -> list[Valor] | None:
        e = chamada.expr
        if e.nome not in ("setAttribute", "putValue") or e.receptor is None or len(chamada.args) != 2:
            return None
        r = e.receptor
        eh_sessao = (r.tipo == "chamada" and r.nome == "getSession") or (
            r.tipo == "var" and r.nome in (ctx or set())
        )
        return list(chamada.args) if eh_sessao else None


registrar(TRUST001())
