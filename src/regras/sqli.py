"""Regra SQLI001: possível SQL Injection (CWE 89). Contrato em docs/contrato_SQLI001.md.

Esta regra olha apenas o código analisado; não consulta rótulos, nomes de
arquivo nem IDs do OWASP Benchmark.
"""

from __future__ import annotations

from ..fluxo import Estado, ResultadoFluxo
from ..parser_java import Expr, Metodo
from ..schemas import Achado, Limitacao, ResultadoRegra
from .base import Regra, registrar

FONTES = {"getParameter", "getHeader", "getCookies", "getQueryString", "getParameterValues"}
DESTINOS = {"execute", "executeQuery", "executeUpdate", "executeLargeUpdate", "addBatch", "prepareStatement"}


class SQLI001(Regra):
    id = "SQLI001"
    cwe = 89
    nome = "SQL Injection"
    versao = "0.1.0"

    def fonte(self, expr: Expr) -> str | None:
        if expr.tipo == "chamada" and expr.nome in FONTES and expr.receptor is not None:
            return expr.texto
        return None

    def analisar(self, metodo: Metodo, fluxo: ResultadoFluxo) -> ResultadoRegra:
        achados: list[Achado] = []
        limitacoes: list[Limitacao] = []
        for linha, motivo in fluxo.limitacoes:
            limitacoes.append(Limitacao(regra=self.id, metodo=metodo.nome, linha=linha, motivo=motivo))

        for chamada in fluxo.chamadas:
            expr = chamada.expr
            if expr.nome not in DESTINOS or expr.receptor is None or not chamada.args:
                continue
            consulta = chamada.args[0]  # só o primeiro argumento é a string SQL
            if consulta.estado is Estado.EXTERNA:
                achados.append(Achado(
                    id="",  # o scanner numera
                    regra=self.id, cwe=self.cwe, metodo=metodo.nome,
                    linhas=sorted({expr.linha, *_linhas((*consulta.percurso, consulta.fonte or ""))}),
                    fonte=consulta.fonte or "",
                    destino=f"{expr.texto} (linha {expr.linha})",
                    percurso=list(consulta.percurso),
                    evidencia=expr.texto,
                    motivo="Valor externo chega à consulta passada a um destino SQL.",
                ))
            elif consulta.estado is Estado.DESCONHECIDA:
                limitacoes.append(Limitacao(
                    regra=self.id, metodo=metodo.nome, linha=expr.linha,
                    motivo=f"origem da consulta em {expr.texto} não pôde ser determinada",
                ))
        return ResultadoRegra(achados=achados, limitacoes=limitacoes)


def _linhas(percurso: tuple[str, ...]) -> list[int]:
    linhas = []
    for passo in percurso:
        if passo.endswith(")") and "(linha " in passo:
            linhas.append(int(passo.rsplit("(linha ", 1)[1].rstrip(")")))
    return linhas


registrar(SQLI001())
