"""Regra WEAKRAND001: gerador pseudoaleatório fraco (CWE 330). Contrato em docs/contrato_WEAKRAND001.md.

Esta regra olha apenas o código analisado; não consulta rótulos, nomes de
arquivo nem IDs do OWASP Benchmark.
"""

from __future__ import annotations

from ..fluxo import ResultadoFluxo
from ..parser_java import Expr, Metodo
from ..schemas import Limitacao, ResultadoRegra
from .base import Regra, registrar
from .comum import achado_padrao, chamadas_visiveis

CRIACAO_FRACA = {"new Random", "new SplittableRandom"}
CRIACAO_SEGURA = {"new SecureRandom"}
USO = {"nextInt", "nextLong", "nextDouble", "nextFloat", "nextBoolean", "nextGaussian", "nextBytes"}


def _origem(e: Expr | None) -> str:
    """'fraca', 'segura' ou 'desconhecida' para a expressão que cria/obtém o gerador."""
    if e is None or e.tipo != "chamada":
        return "desconhecida"
    rec = e.receptor.texto if e.receptor is not None else None
    if e.nome in CRIACAO_FRACA or (e.nome == "current" and rec == "ThreadLocalRandom"):
        return "fraca"
    if e.nome in CRIACAO_SEGURA or (e.nome == "getInstance" and rec in ("SecureRandom", "java.security.SecureRandom")):
        return "segura"
    return "desconhecida"


class WEAKRAND001(Regra):
    id = "WEAKRAND001"
    cwe = 330
    nome = "Aleatoriedade fraca"
    versao = "0.1.0"

    def analisar(self, metodo: Metodo, fluxo: ResultadoFluxo) -> ResultadoRegra:
        achados = []
        limitacoes: list[Limitacao] = []
        vistos: set[tuple[int, str]] = set()
        for e in chamadas_visiveis(metodo, fluxo):
            rec = e.receptor.texto if e.receptor is not None else None
            chave = (e.linha, e.texto)
            fraca = (
                e.nome in CRIACAO_FRACA
                or (e.nome == "random" and rec in ("Math", "java.lang.Math"))
                or (e.nome == "current" and rec in ("ThreadLocalRandom", "java.util.concurrent.ThreadLocalRandom"))
            )
            if fraca and chave not in vistos:
                vistos.add(chave)
                achados.append(achado_padrao(
                    self, metodo, e,
                    "Gerador pseudoaleatório não criptográfico; use SecureRandom para valores sensíveis."))
            elif e.nome in USO and e.receptor is not None:
                if e.receptor.tipo == "var":
                    origem = self._origem_na_linha(metodo, e.receptor.nome, e.linha)
                else:
                    origem = _origem(e.receptor)
                if origem == "desconhecida" and chave not in vistos:
                    vistos.add(chave)
                    limitacoes.append(Limitacao(
                        regra=self.id, metodo=metodo.nome, linha=e.linha,
                        motivo=f"origem do gerador em {e.texto} não pôde ser determinada"))
        return ResultadoRegra(achados=achados, limitacoes=limitacoes)

    @staticmethod
    def _origem_na_linha(metodo: Metodo, nome: str, linha_uso: int) -> str:
        origem = "desconhecida"
        for ins in metodo.instrucoes:
            if ins.linha > linha_uso:
                break
            if ins.tipo == "atribuicao" and ins.alvo == nome:
                origem = _origem(ins.expr)
            elif ins.tipo == "controle" and nome in ins.escreve:
                origem = "desconhecida"
        return origem


registrar(WEAKRAND001())
