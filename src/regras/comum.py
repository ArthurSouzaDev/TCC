"""Peças compartilhadas pelas regras da Fase A (padrão) e da Fase B (fluxo).

Nada aqui conhece o Benchmark. `sqli.py` não depende deste módulo.
"""

from __future__ import annotations

from ..fluxo import DESCONHECIDO, ChamadaObservada, Estado, ResultadoFluxo, Valor
from ..parser_java import Expr, Metodo
from ..schemas import Achado, Limitacao, ResultadoRegra
from .base import Regra

# Fontes externas de dados HTTP (as mesmas de SQLI001; ver docs/contrato_SQLI001.md).
FONTES_WEB = {"getParameter", "getHeader", "getCookies", "getQueryString", "getParameterValues"}


def fonte_web(expr: Expr) -> str | None:
    if expr.tipo == "chamada" and expr.nome in FONTES_WEB and expr.receptor is not None:
        return expr.texto
    return None


def linhas_do_percurso(percurso: tuple[str, ...]) -> list[int]:
    linhas = []
    for passo in percurso:
        if passo.endswith(")") and "(linha " in passo:
            linhas.append(int(passo.rsplit("(linha ", 1)[1].rstrip(")")))
    return linhas


def texto_literal(expr: Expr) -> str | None:
    """Conteúdo de um literal de string simples ("abc"); None se não for."""
    t = expr.texto
    if expr.tipo == "literal" and len(t) >= 2 and t.startswith('"') and t.endswith('"') and not t.startswith('"""'):
        return t[1:-1]
    return None


def resolver_literal(metodo: Metodo, expr: Expr, linha_uso: int) -> str | None:
    """Valor de string de `expr` se for literal, ou variável cuja última atribuição
    anterior ao uso (no mesmo método) é um literal e nenhuma construção opaca a escreve.
    Caso contrário None (o chamador registra limitação)."""
    direto = texto_literal(expr)
    if direto is not None or expr.tipo != "var":
        return direto
    valor: Expr | None = None
    for ins in metodo.instrucoes:
        if ins.linha > linha_uso:
            break
        if ins.tipo == "atribuicao" and ins.alvo == expr.nome:
            valor = ins.expr
        elif ins.tipo == "controle" and expr.nome in ins.escreve:
            valor = None
    return texto_literal(valor) if valor is not None else None


def chamadas_visiveis(metodo: Metodo, fluxo: ResultadoFluxo) -> list[Expr]:
    """Chamadas para regras de padrão: as do trecho linear (já com o fluxo) mais as que estão
    dentro de if/for/while/switch/catch..., vistas SEM fluxo de dados. Quem usa só precisa de
    argumentos literais, então não depende de percorrer essas construções (ver contratos)."""
    exprs = [c.expr for c in fluxo.chamadas]
    for ins in metodo.instrucoes:
        if ins.tipo == "controle":
            exprs.extend(ins.chamadas)
    return exprs


class RegraFluxo(Regra):
    """Regra fonte -> destino sobre o motor de fluxo existente.

    A subclasse define `alvos()`: dado uma chamada observada, devolve os valores dos
    argumentos sensíveis (None se a chamada não for um destino da regra). Mesmo
    comportamento da SQLI001: externa -> achado; só desconhecida -> limitação;
    conhecida -> nada.
    """

    motivo_achado: str = ""
    descricao_destino: str = "destino"

    def fonte(self, expr: Expr) -> str | None:
        return fonte_web(expr)

    def contexto(self, metodo: Metodo) -> object:
        return None

    def alvos(self, chamada: ChamadaObservada, ctx: object) -> list[Valor] | None:
        raise NotImplementedError

    def analisar(self, metodo: Metodo, fluxo: ResultadoFluxo) -> ResultadoRegra:
        achados: list[Achado] = []
        ctx = self.contexto(metodo)
        # Construção não analisada só é limitação desta regra se esconde um DESTINO dela.
        # Variáveis escritas lá dentro já viram desconhecidas no fluxo e, se chegarem a um
        # destino visível, geram a limitação "origem do argumento" mais abaixo. (A SQLI001
        # usa o critério mais amplo: toda construção não analisada é limitação.)
        limitacoes: list[Limitacao] = []
        for ins in metodo.instrucoes:
            if ins.tipo != "controle":
                continue
            for e in ins.chamadas:
                cega = ChamadaObservada(e, DESCONHECIDO if e.receptor is not None else None,
                                        tuple(DESCONHECIDO for _ in e.args))
                if self.alvos(cega, ctx) is not None:
                    limitacoes.append(Limitacao(
                        regra=self.id, metodo=metodo.nome, linha=ins.linha,
                        motivo=f"construção '{ins.construcao}' não analisada contém destino {e.texto}"))
                    break
        for chamada in fluxo.chamadas:
            valores = self.alvos(chamada, ctx)
            if valores is None:
                continue
            expr = chamada.expr
            externo = next((v for v in valores if v.estado is Estado.EXTERNA), None)
            if externo is not None:
                achados.append(Achado(
                    id="", regra=self.id, cwe=self.cwe, metodo=metodo.nome,
                    linhas=sorted({expr.linha, *linhas_do_percurso((*externo.percurso, externo.fonte or ""))}),
                    fonte=externo.fonte or "",
                    destino=f"{expr.texto} (linha {expr.linha})",
                    percurso=list(externo.percurso),
                    evidencia=expr.texto,
                    motivo=self.motivo_achado,
                ))
            elif any(v.estado is Estado.DESCONHECIDA for v in valores):
                limitacoes.append(Limitacao(
                    regra=self.id, metodo=metodo.nome, linha=expr.linha,
                    motivo=f"origem do argumento em {expr.texto} não pôde ser determinada",
                ))
        return ResultadoRegra(achados=achados, limitacoes=limitacoes)


def achado_padrao(regra: Regra, metodo: Metodo, expr: Expr, motivo: str, evidencia: str | None = None) -> Achado:
    return Achado(
        id="", regra=regra.id, cwe=regra.cwe, metodo=metodo.nome, linhas=[expr.linha],
        fonte="(regra de padrão: sem fonte externa)",
        destino=f"{expr.texto} (linha {expr.linha})",
        percurso=[], evidencia=evidencia or expr.texto, motivo=motivo,
    )
