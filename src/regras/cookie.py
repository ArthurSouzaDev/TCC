"""Regra COOKIE001: cookie sem atributo Secure (CWE 614). Contrato em docs/contrato_COOKIE001.md.

Regra de ausência: rastreia objetos `Cookie` por variável local, em ordem linear.
Esta regra olha apenas o código analisado; não consulta rótulos, nomes de
arquivo nem IDs do OWASP Benchmark.
"""

from __future__ import annotations

from dataclasses import dataclass

from ..fluxo import ResultadoFluxo
from ..parser_java import Expr, Metodo
from ..schemas import Achado, Limitacao, ResultadoRegra
from .base import Regra, registrar

LIGADO, DESLIGADO, NAO_DEFINIDO, INDETERMINADO = "ligado", "desligado", "nao_definido", "indeterminado"


@dataclass
class _Cookie:
    linha_criacao: int
    texto_criacao: str
    secure: str = NAO_DEFINIDO
    motivo_indeterminado: str = ""


def _percorrer(expr: Expr):
    """Chamadas dentro de `expr` em ordem de avaliação (receptor, argumentos, a própria)."""
    if expr.tipo == "chamada":
        if expr.receptor is not None:
            yield from _percorrer(expr.receptor)
        for a in expr.args:
            yield from _percorrer(a)
        yield expr
    elif expr.tipo == "concat":
        for p in expr.partes:
            yield from _percorrer(p)


class COOKIE001(Regra):
    id = "COOKIE001"
    cwe = 614
    nome = "Cookie sem Secure"
    versao = "0.1.0"

    def analisar(self, metodo: Metodo, fluxo: ResultadoFluxo) -> ResultadoRegra:
        achados: list[Achado] = []
        limitacoes: list[Limitacao] = []
        cookies: dict[str, _Cookie] = {}
        enviados: set[str] = set()  # cookies já passados a addCookie
        envios: dict[str, list[str]] = {}  # cookie -> evidência dos addCookie com achado

        def limitar(linha: int, motivo: str) -> None:
            limitacoes.append(Limitacao(regra=self.id, metodo=metodo.nome, linha=linha, motivo=motivo))

        def indeterminar(nome: str, motivo: str) -> None:
            c = cookies.get(nome)
            if c is not None:
                c.secure, c.motivo_indeterminado = INDETERMINADO, motivo

        def chamada(e: Expr, condicional: bool) -> None:
            rec = e.receptor
            if e.nome == "setSecure" and rec is not None and rec.tipo == "var" and rec.nome in cookies:
                c = cookies[rec.nome]
                arg = e.args[0].texto if e.args else ""
                if rec.nome in enviados:
                    # o achado já emitido para esse envio vira limitação: o efeito depende do contêiner
                    achados[:] = [a for a in achados if a.evidencia not in envios.get(rec.nome, ())]
                    indeterminar(rec.nome, f"setSecure após addCookie (linha {e.linha}): depende do contêiner")
                    limitar(e.linha, f"setSecure(...) em '{rec.nome}' depois de addCookie: o efeito depende do contêiner")
                elif condicional:
                    indeterminar(rec.nome, f"setSecure dentro de construção não analisada (linha {e.linha})")
                elif arg == "true":
                    c.secure = LIGADO
                elif arg == "false":
                    c.secure = DESLIGADO
                else:
                    indeterminar(rec.nome, f"setSecure com argumento não literal (linha {e.linha})")
                return
            if e.nome == "addCookie" and len(e.args) == 1:
                self._enviar(metodo, e, e.args[0], cookies, enviados, envios, achados, limitar)
                return
            # qualquer outra chamada que receba o cookie como argumento: ele escapou
            for a in e.args:
                if a.tipo == "var" and a.nome in cookies:
                    indeterminar(a.nome, f"cookie passado a {e.nome or 'chamada'} (linha {e.linha})")

        for ins in metodo.instrucoes:
            if ins.tipo in ("atribuicao", "chamada"):
                for e in _percorrer(ins.expr):
                    if ins.tipo == "atribuicao" and e is ins.expr and e.nome == "new Cookie":
                        continue  # a criação é tratada abaixo, depois dos argumentos
                    chamada(e, condicional=False)
                if ins.tipo == "atribuicao":
                    expr = ins.expr
                    if expr.tipo == "chamada" and expr.nome == "new Cookie":
                        cookies[ins.alvo] = _Cookie(ins.linha, expr.texto)
                        enviados.discard(ins.alvo)
                    else:
                        if expr.tipo == "var" and expr.nome in cookies:
                            indeterminar(expr.nome, f"cookie copiado para {ins.alvo} (linha {ins.linha})")
                        cookies.pop(ins.alvo, None)  # reatribuída: deixa de ser rastreada
            elif ins.tipo == "controle":
                for nome in ins.escreve:
                    indeterminar(nome, f"variável escrita em construção '{ins.construcao}' não analisada")
                for e in ins.chamadas:
                    chamada(e, condicional=True)

        return ResultadoRegra(achados=achados, limitacoes=limitacoes)

    def _enviar(self, metodo, e, arg, cookies, enviados, envios, achados, limitar) -> None:
        if arg.tipo == "chamada" and arg.nome == "new Cookie":
            achados.append(self._achado(metodo, e, arg.linha, arg.texto,
                                        "Cookie criado e enviado sem possibilidade de setSecure(true)."))
        elif arg.tipo == "var" and arg.nome in cookies:
            c = cookies[arg.nome]
            if c.secure in (NAO_DEFINIDO, DESLIGADO):
                estado = "sem setSecure(true)" if c.secure == NAO_DEFINIDO else "com setSecure(false)"
                achados.append(self._achado(
                    metodo, e, c.linha_criacao, c.texto_criacao,
                    f"Cookie '{arg.nome}' enviado por addCookie {estado}; o atributo Secure não está ativo.",
                    passo=f"{arg.nome} <- {c.texto_criacao} (linha {c.linha_criacao})"))
                envios.setdefault(arg.nome, []).append(e.texto)
            elif c.secure == INDETERMINADO:
                limitar(e.linha, f"estado de Secure do cookie '{arg.nome}' em {e.texto} indeterminado: {c.motivo_indeterminado}")
            enviados.add(arg.nome)
        else:
            limitar(e.linha, f"origem do cookie em {e.texto} não pôde ser determinada")

    def _achado(self, metodo, e, linha_criacao, texto_criacao, motivo, passo=None) -> Achado:
        return Achado(
            id="", regra=self.id, cwe=self.cwe, metodo=metodo.nome,
            linhas=sorted({linha_criacao, e.linha}),
            fonte=f"{texto_criacao} (linha {linha_criacao})",
            destino=f"{e.texto} (linha {e.linha})",
            percurso=[passo] if passo else [],
            evidencia=e.texto, motivo=motivo,
        )


registrar(COOKIE001())
