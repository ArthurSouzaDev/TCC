"""Regra CRYPTO001: criptografia fraca (CWE 327). Contrato em docs/contrato_CRYPTO001.md.

Esta regra olha apenas o código analisado; não consulta rótulos, nomes de
arquivo nem IDs do OWASP Benchmark.
"""

from __future__ import annotations

from ..fluxo import ResultadoFluxo
from ..parser_java import Metodo
from ..schemas import Limitacao, ResultadoRegra
from .base import Regra, registrar
from .comum import achado_padrao, chamadas_visiveis, resolver_literal

ALGORITMOS_FRACOS = {"DES", "DESEDE", "TRIPLEDES", "RC2", "RC4", "ARCFOUR"}
RECEPTORES = {"Cipher", "javax.crypto.Cipher"}


def avaliar_transformacao(transformacao: str) -> str | None:
    """Motivo se a transformação for fraca, senão None."""
    partes = [p.strip().upper() for p in transformacao.split("/")]
    alg = partes[0]
    modo = partes[1] if len(partes) > 1 else None
    if alg in ALGORITMOS_FRACOS:
        return f"Algoritmo de cifra fraco ou descontinuado ({partes[0]})."
    if modo == "ECB" and alg != "RSA":
        return "Modo ECB não esconde padrões do texto claro."
    if alg == "AES" and modo is None:
        return "AES sem modo explícito: o provedor padrão assume ECB."
    return None


class CRYPTO001(Regra):
    id = "CRYPTO001"
    cwe = 327
    nome = "Criptografia fraca"
    versao = "0.1.0"

    def analisar(self, metodo: Metodo, fluxo: ResultadoFluxo) -> ResultadoRegra:
        achados = []
        limitacoes: list[Limitacao] = []
        for e in chamadas_visiveis(metodo, fluxo):
            rec = e.receptor.texto if e.receptor is not None else None
            if e.nome != "getInstance" or rec not in RECEPTORES or not e.args:
                continue
            transformacao = resolver_literal(metodo, e.args[0], e.linha)
            if transformacao is None:
                limitacoes.append(Limitacao(
                    regra=self.id, metodo=metodo.nome, linha=e.linha,
                    motivo=f"transformação em {e.texto} não pôde ser determinada"))
                continue
            motivo = avaliar_transformacao(transformacao)
            if motivo:
                achados.append(achado_padrao(self, metodo, e, f"{motivo} Transformação: {transformacao}."))
        return ResultadoRegra(achados=achados, limitacoes=limitacoes)


registrar(CRYPTO001())
