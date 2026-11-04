"""Interface das regras e registro das regras disponíveis."""

from __future__ import annotations

from abc import ABC, abstractmethod

from ..fluxo import ResultadoFluxo
from ..parser_java import Expr, Metodo
from ..schemas import ResultadoRegra


class Regra(ABC):
    id: str
    cwe: int
    nome: str
    versao: str

    def fonte(self, expr: Expr) -> str | None:
        """Descrição da fonte externa se `expr` for uma, senão None."""
        return None

    def sanitizador(self, expr: Expr) -> bool:
        """True se `expr` é uma chamada que neutraliza o valor para esta regra."""
        return False

    @abstractmethod
    def analisar(self, metodo: Metodo, fluxo: ResultadoFluxo) -> ResultadoRegra:
        """Decide, para um método já percorrido pelo fluxo, se há achados."""


REGRAS: dict[str, Regra] = {}


def registrar(regra: Regra) -> Regra:
    REGRAS[regra.id] = regra
    return regra


def selecionar(ids: list[str] | None = None) -> list[Regra]:
    """None = revisão geral (todas as regras); lista = revisão dedicada."""
    if ids is None:
        return list(REGRAS.values())
    desconhecidas = [i for i in ids if i not in REGRAS]
    if desconhecidas:
        raise KeyError(f"regras desconhecidas: {desconhecidas}")
    return [REGRAS[i] for i in ids]
