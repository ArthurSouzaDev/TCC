"""Motor de fluxo de dados, genérico (nada específico de SQL).

Percorre as instruções de um método em ordem e mantém, para cada variável,
um estado: externa, conhecida ou desconhecida. Registra todas as chamadas
vistas com o estado do receptor e dos argumentos naquele ponto; quem decide
se isso é uma vulnerabilidade são as regras.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable
from dataclasses import dataclass, field
from enum import Enum

from .parser_java import Expr, Metodo


class Estado(str, Enum):
    EXTERNA = "externa"  # veio de uma fonte externa reconhecida
    CONHECIDA = "conhecida"  # constante ou redefinida com algo seguro
    DESCONHECIDA = "desconhecida"  # não foi possível determinar


@dataclass(frozen=True)
class Valor:
    estado: Estado
    fonte: str | None = None  # ex.: 'request.getParameter("id") (linha 7)'
    percurso: tuple[str, ...] = ()


CONHECIDO = Valor(Estado.CONHECIDA)
DESCONHECIDO = Valor(Estado.DESCONHECIDA)

# Recebe uma expressão e devolve a descrição da fonte, ou None se não for fonte.
ReconhecedorFonte = Callable[[Expr], str | None]
# Recebe uma expressão e diz se é um sanitizador (o resultado vira 'conhecido').
ReconhecedorSanitizador = Callable[[Expr], bool]


@dataclass(frozen=True)
class ChamadaObservada:
    expr: Expr
    receptor: Valor | None
    args: tuple[Valor, ...]


@dataclass
class ResultadoFluxo:
    chamadas: list[ChamadaObservada] = field(default_factory=list)
    # (linha, motivo) de tudo que tornou a análise parcial
    limitacoes: list[tuple[int, str]] = field(default_factory=list)


def analisar_fluxo(
    metodo: Metodo,
    fontes: Iterable[ReconhecedorFonte],
    sanitizadores: Iterable[ReconhecedorSanitizador] = (),
) -> ResultadoFluxo:
    return _Fluxo(list(fontes), list(sanitizadores)).percorrer(metodo)


class _Fluxo:
    def __init__(self, fontes: list[ReconhecedorFonte], sanitizadores: list[ReconhecedorSanitizador]):
        self._fontes = fontes
        self._sanitizadores = sanitizadores
        self._estado: dict[str, Valor] = {}
        self._res = ResultadoFluxo()

    def percorrer(self, metodo: Metodo) -> ResultadoFluxo:
        for ins in metodo.instrucoes:
            if ins.tipo == "atribuicao":
                valor = self._avaliar(ins.expr)
                if valor.estado is Estado.EXTERNA:
                    valor = Valor(valor.estado, valor.fonte,
                                  valor.percurso + (f"{ins.alvo} <- {ins.expr.texto} (linha {ins.linha})",))
                self._estado[ins.alvo] = valor  # redefinição substitui a marca anterior
            elif ins.tipo == "chamada":
                self._avaliar(ins.expr)
            elif ins.tipo == "controle":
                if ins.parcial:
                    self._res.limitacoes.append(
                        (ins.linha, f"construção '{ins.construcao}' não analisada")
                    )
                for nome in ins.escreve:
                    self._estado[nome] = DESCONHECIDO
        return self._res

    def _avaliar(self, expr: Expr) -> Valor:
        if expr.tipo == "literal":
            return CONHECIDO
        if expr.tipo == "var":
            return self._estado.get(expr.nome, DESCONHECIDO)
        if expr.tipo == "concat":
            return self._combinar([self._avaliar(p) for p in expr.partes])
        if expr.tipo == "chamada":
            receptor = self._avaliar(expr.receptor) if expr.receptor is not None else None
            args = tuple(self._avaliar(a) for a in expr.args)
            self._res.chamadas.append(ChamadaObservada(expr, receptor, args))
            if any(eh_sanitizador(expr) for eh_sanitizador in self._sanitizadores):
                return CONHECIDO  # valor tratado por um sanitizador da regra
            for reconhece in self._fontes:
                descricao = reconhece(expr)
                if descricao is not None:
                    return Valor(Estado.EXTERNA, f"{descricao} (linha {expr.linha})")
            return DESCONHECIDO  # chamada desconhecida
        return DESCONHECIDO

    @staticmethod
    def _combinar(valores: list[Valor]) -> Valor:
        for v in valores:
            if v.estado is Estado.EXTERNA:
                return v
        if any(v.estado is Estado.DESCONHECIDA for v in valores):
            return DESCONHECIDO
        return CONHECIDO
