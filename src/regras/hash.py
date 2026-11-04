"""Regra HASH001: hash fraco (CWE 328). Contrato em docs/contrato_HASH001.md.

Esta regra olha apenas o código analisado; não consulta rótulos, nomes de
arquivo nem IDs do OWASP Benchmark.
"""

from __future__ import annotations

from ..fluxo import ResultadoFluxo
from ..parser_java import Metodo
from ..schemas import Limitacao, ResultadoRegra
from .base import Regra, registrar
from .comum import achado_padrao, chamadas_visiveis, resolver_literal

FRACOS = {"MD2", "MD4", "MD5", "SHA", "SHA1", "SHA-1"}
RECEPTORES_MD = {"MessageDigest", "java.security.MessageDigest"}
DIGESTUTILS = {"md2", "md2Hex", "md5", "md5Hex", "sha", "shaHex", "sha1", "sha1Hex"}


class HASH001(Regra):
    id = "HASH001"
    cwe = 328
    nome = "Hash fraco"
    versao = "0.1.0"

    def analisar(self, metodo: Metodo, fluxo: ResultadoFluxo) -> ResultadoRegra:
        achados = []
        limitacoes: list[Limitacao] = []
        for e in chamadas_visiveis(metodo, fluxo):
            rec = e.receptor.texto if e.receptor is not None else None
            if e.nome == "getInstance" and rec in RECEPTORES_MD and e.args:
                algoritmo = resolver_literal(metodo, e.args[0], e.linha)
                if algoritmo is None:
                    limitacoes.append(Limitacao(
                        regra=self.id, metodo=metodo.nome, linha=e.linha,
                        motivo=f"algoritmo em {e.texto} não pôde ser determinado"))
                elif algoritmo.strip().upper() in FRACOS:
                    achados.append(achado_padrao(
                        self, metodo, e, f"Algoritmo de hash fraco ({algoritmo}) em MessageDigest.getInstance."))
            elif e.nome in DIGESTUTILS and rec == "DigestUtils":
                achados.append(achado_padrao(
                    self, metodo, e, f"Algoritmo de hash fraco (DigestUtils.{e.nome})."))
        return ResultadoRegra(achados=achados, limitacoes=limitacoes)


registrar(HASH001())
