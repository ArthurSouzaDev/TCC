"""Regra XSS001: possível Cross-Site Scripting refletido (CWE 79). Contrato em docs/contrato_XSS001.md.

Esta regra olha apenas o código analisado; não consulta rótulos, nomes de
arquivo nem IDs do OWASP Benchmark. Trata a saída como HTML genérico: não
distingue contexto de atributo, JavaScript ou URL (limitação declarada).
"""

from __future__ import annotations

from ..fluxo import Estado, ResultadoFluxo, Valor
from ..parser_java import Expr, Metodo
from ..schemas import Achado, Limitacao, ResultadoRegra
from .base import Regra, registrar

# Servlet API: ServletRequest / HttpServletRequest
FONTES = {
    "getParameter", "getParameterValues", "getParameterMap", "getHeader", "getHeaders",
    "getCookies", "getQueryString", "getRequestURI", "getRequestURL", "getPathInfo", "getPathTranslated",
}
# Métodos que obtêm o escritor da resposta (ServletResponse)
ESCRITORES = {"getWriter", "getOutputStream"}
DESTINOS_PRIMEIRO_ARG = {"print", "println", "write", "append"}
DESTINOS_TODOS_ARGS = {"format", "printf"}
# Codificadores de saída HTML (OWASP Java Encoder, ESAPI, Commons Text/Lang, Spring)
SANITIZADORES = {
    "forHtml", "forHtmlContent", "forHtmlAttribute", "forHtmlUnquotedAttribute",
    "encodeForHTML", "encodeForHTMLAttribute",
    "escapeHtml", "escapeHtml3", "escapeHtml4",
    "htmlEscape",
}


class XSS001(Regra):
    id = "XSS001"
    cwe = 79
    nome = "Cross-Site Scripting (refletido)"
    versao = "0.1.0"

    def fonte(self, expr: Expr) -> str | None:
        if expr.tipo == "chamada" and expr.nome in FONTES and expr.receptor is not None:
            return expr.texto
        return None

    def sanitizador(self, expr: Expr) -> bool:
        return expr.tipo == "chamada" and expr.nome in SANITIZADORES and expr.receptor is not None

    def analisar(self, metodo: Metodo, fluxo: ResultadoFluxo) -> ResultadoRegra:
        achados: list[Achado] = []
        limitacoes: list[Limitacao] = []
        for linha, motivo in fluxo.limitacoes:
            limitacoes.append(Limitacao(regra=self.id, metodo=metodo.nome, linha=linha, motivo=motivo))

        variaveis_escritor = _variaveis_escritor(metodo)
        for chamada in fluxo.chamadas:
            expr = chamada.expr
            if expr.receptor is None or not chamada.args or not _eh_escritor(expr.receptor, variaveis_escritor):
                continue
            if expr.nome in DESTINOS_PRIMEIRO_ARG:
                verificados: tuple[Valor, ...] = chamada.args[:1]
            elif expr.nome in DESTINOS_TODOS_ARGS:
                verificados = chamada.args
            else:
                continue
            externo = next((v for v in verificados if v.estado is Estado.EXTERNA), None)
            if externo is not None:
                achados.append(Achado(
                    id="",  # o scanner numera
                    regra=self.id, cwe=self.cwe, metodo=metodo.nome,
                    linhas=sorted({expr.linha, *_linhas((*externo.percurso, externo.fonte or ""))}),
                    fonte=externo.fonte or "",
                    destino=f"{expr.texto} (linha {expr.linha})",
                    percurso=list(externo.percurso),
                    evidencia=expr.texto,
                    motivo="Valor externo é escrito na resposta HTTP sem sanitizador HTML reconhecido.",
                ))
            elif any(v.estado is Estado.DESCONHECIDA for v in verificados):
                limitacoes.append(Limitacao(
                    regra=self.id, metodo=metodo.nome, linha=expr.linha,
                    motivo=f"origem do valor escrito em {expr.texto} não pôde ser determinada",
                ))
        return ResultadoRegra(achados=achados, limitacoes=limitacoes)


def _variaveis_escritor(metodo: Metodo) -> set[str]:
    """Variáveis atribuídas uma única vez, com o resultado de getWriter()/getOutputStream()."""
    origem: dict[str, list[bool]] = {}
    for ins in metodo.instrucoes:
        if ins.tipo == "atribuicao":
            origem.setdefault(ins.alvo, []).append(_chama_escritor(ins.expr))
        elif ins.tipo == "controle":
            for nome in ins.escreve:  # reatribuída em trecho não analisado
                origem.setdefault(nome, []).append(False)
    return {nome for nome, lista in origem.items() if lista == [True]}


def _chama_escritor(expr: Expr) -> bool:
    return expr.tipo == "chamada" and expr.nome in ESCRITORES and expr.receptor is not None


def _eh_escritor(receptor: Expr, variaveis: set[str]) -> bool:
    if receptor.tipo == "var":
        return receptor.nome in variaveis
    return _chama_escritor(receptor)


def _linhas(percurso: tuple[str, ...]) -> list[int]:
    linhas = []
    for passo in percurso:
        if passo.endswith(")") and "(linha " in passo:
            linhas.append(int(passo.rsplit("(linha ", 1)[1].rstrip(")")))
    return linhas


registrar(XSS001())
