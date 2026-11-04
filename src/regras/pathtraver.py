"""Regra PATH001: path traversal (CWE 22). Contrato em docs/contrato_PATH001.md.

Esta regra olha apenas o código analisado; não consulta rótulos, nomes de
arquivo nem IDs do OWASP Benchmark.
"""

from __future__ import annotations

from ..fluxo import ChamadaObservada, Valor
from .base import registrar
from .comum import RegraFluxo

# construtores cujo 1º argumento é o caminho (os demais, se houver, não são caminho)
CONSTRUTORES_PRIMEIRO_ARG = {
    "new FileInputStream", "new FileOutputStream", "new FileReader", "new FileWriter", "new RandomAccessFile",
}


class PATH001(RegraFluxo):
    id = "PATH001"
    cwe = 22
    nome = "Path traversal"
    versao = "0.1.0"
    motivo_achado = "Valor externo chega ao caminho de um arquivo."

    def alvos(self, chamada: ChamadaObservada, ctx: object) -> list[Valor] | None:
        e = chamada.expr
        if not chamada.args:
            return None
        if e.nome == "new File":
            return list(chamada.args)
        if e.nome in CONSTRUTORES_PRIMEIRO_ARG:
            return [chamada.args[0]]
        if e.nome in ("get", "of") and e.receptor is not None and e.receptor.texto in (
            "Paths", "Path", "java.nio.file.Paths", "java.nio.file.Path",
        ):
            return list(chamada.args)
        return None


registrar(PATH001())
