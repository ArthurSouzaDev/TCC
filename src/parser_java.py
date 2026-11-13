"""Adaptador entre a biblioteca de parsing (tree-sitter) e o resto do projeto.

Converte o código Java em uma representação própria e pequena: métodos com uma
lista linear de instruções (atribuições, chamadas, construções de controle) e
expressões simplificadas. Nenhuma decisão de segurança é tomada aqui.
Se a biblioteca for trocada, somente este arquivo muda.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import tree_sitter_java
from tree_sitter import Language, Node, Parser

_PARSER = Parser(Language(tree_sitter_java.language()))

# Construções que não são analisadas: viram análise parcial.
_CONTROLE = {
    "if_statement": "if",
    "for_statement": "for",
    "enhanced_for_statement": "for",
    "while_statement": "while",
    "do_statement": "do",
    "switch_expression": "switch",
    "switch_statement": "switch",
    "try_with_resources_statement": "try-with-resources",
    "synchronized_statement": "synchronized",
    "labeled_statement": "rótulo",
}


class ErroParsing(Exception):
    """O arquivo tem erro de sintaxe e não pode ser analisado."""

    def __init__(self, linha: int, trecho: str):
        super().__init__(f"erro de sintaxe na linha {linha}: {trecho!r}")
        self.linha = linha
        self.trecho = trecho


@dataclass(frozen=True)
class Expr:
    """Expressão simplificada.

    tipo: "literal", "var", "concat", "chamada" ou "outro".
    """

    tipo: str
    linha: int
    texto: str
    nome: str | None = None  # variável ou método chamado
    receptor: Expr | None = None  # só em "chamada"
    args: tuple[Expr, ...] = ()  # só em "chamada"
    partes: tuple[Expr, ...] = ()  # só em "concat"


@dataclass(frozen=True)
class Instrucao:
    """tipo: "atribuicao", "chamada" ou "controle"."""

    tipo: str
    linha: int
    alvo: str | None = None  # atribuição: variável que recebe o valor
    expr: Expr | None = None  # atribuição ou chamada
    construcao: str | None = None  # controle: "if", "for", "catch"...
    escreve: tuple[str, ...] = ()  # controle: variáveis atribuídas lá dentro
    parcial: bool = True  # controle: torna a análise parcial?
    texto: str = ""  # controle: código-fonte da construção (para regras de padrão)
    # controle: todas as chamadas (e `new X(...)`) dentro da construção, SEM fluxo de dados.
    # O motor de fluxo as ignora; regras de padrão (argumento literal) podem usá-las.
    chamadas: tuple[Expr, ...] = ()


@dataclass(frozen=True)
class Metodo:
    nome: str
    linha_inicio: int
    linha_fim: int
    parametros: tuple[str, ...]
    instrucoes: tuple[Instrucao, ...]


@dataclass(frozen=True)
class ArquivoJava:
    metodos: tuple[Metodo, ...] = field(default_factory=tuple)


def parsear(codigo: str) -> ArquivoJava:
    """Lê o código e devolve seus métodos. Levanta ErroParsing se a sintaxe for inválida."""
    dados = codigo.encode("utf-8")
    arvore = _PARSER.parse(dados)
    if arvore.root_node.has_error:
        raise _primeiro_erro(arvore.root_node, codigo)
    metodos: list[Metodo] = []
    _coletar_metodos(arvore.root_node, metodos)
    return ArquivoJava(metodos=tuple(metodos))


def _primeiro_erro(no: Node, root_texto: str = "") -> ErroParsing:
    achado = _procurar_erro(no)
    alvo = achado or no
    texto = alvo.text.decode("utf-8", "replace").strip()[:60] if alvo.text else ""
    if not texto:  # nó vazio (token ausente): mostra a linha do erro
        linhas = root_texto.splitlines()
        i = alvo.start_point[0]
        texto = linhas[i].strip()[:60] if i < len(linhas) else ""
    return ErroParsing(alvo.start_point[0] + 1, texto)


def _procurar_erro(no: Node) -> Node | None:
    if no.is_error or no.is_missing:
        return no
    for filho in no.children:
        if filho.has_error or filho.is_missing:
            achado = _procurar_erro(filho)
            if achado is not None:
                return achado
    return None


def _coletar_metodos(no: Node, saida: list[Metodo]) -> None:
    if no.type == "method_declaration":
        corpo = no.child_by_field_name("body")
        if corpo is not None:
            saida.append(_converter_metodo(no, corpo))
    for filho in no.children:
        _coletar_metodos(filho, saida)


def _converter_metodo(no: Node, corpo: Node) -> Metodo:
    parametros = []
    lista = no.child_by_field_name("parameters")
    if lista is not None:
        for p in lista.named_children:
            nome = p.child_by_field_name("name")
            if nome is not None:
                parametros.append(_texto(nome))
    instrucoes: list[Instrucao] = []
    _converter_bloco(corpo, instrucoes)
    return Metodo(
        nome=_texto(no.child_by_field_name("name")),
        linha_inicio=no.start_point[0] + 1,
        linha_fim=no.end_point[0] + 1,
        parametros=tuple(parametros),
        instrucoes=tuple(instrucoes),
    )


def _converter_bloco(bloco: Node, saida: list[Instrucao]) -> None:
    for comando in bloco.named_children:
        _converter_comando(comando, saida)


def _converter_comando(no: Node, saida: list[Instrucao]) -> None:
    tipo = no.type
    linha = no.start_point[0] + 1

    if tipo == "local_variable_declaration":
        for decl in no.named_children:
            if decl.type != "variable_declarator":
                continue
            valor = decl.child_by_field_name("value")
            if valor is not None:
                saida.append(
                    Instrucao("atribuicao", decl.start_point[0] + 1,
                              alvo=_texto(decl.child_by_field_name("name")),
                              expr=_converter_expr(valor))
                )
                _codigo_adiado(valor, saida)
    elif tipo == "expression_statement":
        expr = no.named_children[0]
        if expr.type == "assignment_expression":
            esquerda = expr.child_by_field_name("left")
            if esquerda.type == "identifier":
                saida.append(_converter_atribuicao(expr, esquerda))
            else:  # atribuição a campo/array: o valor não é acompanhado, mas a chamada à direita é analisada
                _expressao_solta(expr.child_by_field_name("right"), linha, "atribuição a campo/array", saida)
            _codigo_adiado(expr, saida)
        elif expr.type in ("method_invocation", "object_creation_expression"):
            saida.append(Instrucao("chamada", linha, expr=_converter_expr(expr)))
            _codigo_adiado(expr, saida)
        # demais expressões (i++ etc.): ignoradas
    elif tipo == "block":
        _converter_bloco(no, saida)
    elif tipo == "try_statement":
        # try sem recursos: o corpo é linear; catch/finally não são analisados.
        corpo = no.child_by_field_name("body")
        if corpo is not None:
            _converter_bloco(corpo, saida)
        for filho in no.named_children:
            if filho.type in ("catch_clause", "finally_clause"):
                saida.append(
                    Instrucao("controle", filho.start_point[0] + 1,
                              construcao=filho.type.split("_")[0],
                              escreve=_escritas(filho), parcial=False,
                              texto=_texto(filho), chamadas=_chamadas_dentro(filho))
                )
    elif tipo in _CONTROLE:
        saida.append(
            Instrucao("controle", linha, construcao=_CONTROLE[tipo], escreve=_escritas(no),
                      texto=_texto(no), chamadas=_chamadas_dentro(no))
        )
    elif tipo in ("return_statement", "throw_statement") and no.named_children:
        # `return chamada(...)` / `throw new X(chamada(...))`: a chamada é analisada como uma chamada comum.
        # Antes eram ignorados e um destino dentro deles passava despercebido, sem aviso.
        _expressao_solta(no.named_children[0], linha, tipo.split("_")[0], saida)
        _codigo_adiado(no, saida)
    # break, continue, declarações locais de classe etc.: ignorados


def _expressao_solta(no: Node | None, linha: int, construcao: str, saida: list[Instrucao]) -> None:
    """Expressão cujo valor não é guardado em variável local (return, throw, atribuição a campo).

    Se for uma chamada, vira instrução de chamada (o destino é analisado). Se for outra expressão que
    contém chamadas (ternário etc.), vira construção não analisada: um destino escondido ali torna a
    análise parcial em vez de passar em silêncio."""
    if no is None:
        return
    expr = _converter_expr(no)
    if expr.tipo == "chamada":
        saida.append(Instrucao("chamada", linha, expr=expr))
    elif chamadas := _chamadas_dentro(no):
        saida.append(Instrucao("controle", linha, construcao=construcao, texto=_texto(no), chamadas=chamadas))


_ADIADO = {"lambda_expression": "lambda", "class_body": "classe anônima"}


def _codigo_adiado(no: Node, saida: list[Instrucao]) -> None:
    """Lambda ou classe anônima dentro de `no`: o corpo roda depois, fora do fluxo linear. Não é analisado,
    mas suas chamadas ficam visíveis, para que um destino lá dentro vire limitação e não silêncio."""
    def visitar(n: Node) -> None:
        if n.type in _ADIADO:
            saida.append(Instrucao("controle", n.start_point[0] + 1, construcao=_ADIADO[n.type],
                                   escreve=_escritas(n), texto=_texto(n), chamadas=_chamadas_dentro(n)))
            return
        for filho in n.children:
            visitar(filho)
    visitar(no)


def _converter_atribuicao(no: Node, esquerda: Node) -> Instrucao:
    operador = _texto(no.child_by_field_name("operator"))
    direita = _converter_expr(no.child_by_field_name("right"))
    alvo = _texto(esquerda)
    linha = no.start_point[0] + 1
    if operador == "=":
        expr = direita
    elif operador == "+=":
        anterior = Expr("var", linha, alvo, nome=alvo)
        expr = Expr("concat", linha, _texto(no), partes=(anterior, direita))
    else:
        expr = Expr("outro", linha, _texto(no))
    return Instrucao("atribuicao", linha, alvo=alvo, expr=expr)


def _chamadas_dentro(no: Node) -> tuple[Expr, ...]:
    """Toda invocação de método ou criação de objeto dentro de `no`, em ordem de aparição."""
    saida: list[Expr] = []

    def visitar(n: Node) -> None:
        if n.type in ("method_invocation", "object_creation_expression"):
            saida.append(_converter_expr(n))
        for filho in n.children:
            visitar(filho)

    visitar(no)
    return tuple(saida)


def _escritas(no: Node) -> tuple[str, ...]:
    """Nomes de variáveis atribuídas em qualquer ponto dentro de `no`."""
    nomes: list[str] = []

    def visitar(n: Node) -> None:
        if n.type == "assignment_expression":
            esq = n.child_by_field_name("left")
            if esq is not None and esq.type == "identifier":
                nomes.append(_texto(esq))
        elif n.type == "variable_declarator":
            nomes.append(_texto(n.child_by_field_name("name")))
        for filho in n.children:
            visitar(filho)

    visitar(no)
    return tuple(dict.fromkeys(nomes))


def _converter_expr(no: Node) -> Expr:
    tipo = no.type
    linha = no.start_point[0] + 1
    texto = _texto(no)

    if tipo == "parenthesized_expression":
        return _converter_expr(no.named_children[0])
    if tipo == "cast_expression":
        return _converter_expr(no.child_by_field_name("value"))
    if tipo.endswith("literal") or tipo in ("true", "false"):
        return Expr("literal", linha, texto)
    if tipo == "identifier":
        return Expr("var", linha, texto, nome=texto)
    if tipo == "binary_expression" and _texto(no.child_by_field_name("operator")) == "+":
        partes: list[Expr] = []
        for lado in (no.child_by_field_name("left"), no.child_by_field_name("right")):
            e = _converter_expr(lado)
            partes.extend(e.partes if e.tipo == "concat" else (e,))
        return Expr("concat", linha, texto, partes=tuple(partes))
    if tipo == "method_invocation":
        objeto = no.child_by_field_name("object")
        argumentos = no.child_by_field_name("arguments")
        return Expr(
            "chamada", linha, texto,
            nome=_texto(no.child_by_field_name("name")),
            receptor=_converter_expr(objeto) if objeto is not None else None,
            args=tuple(_converter_expr(a) for a in argumentos.named_children),
        )
    if tipo == "array_creation_expression":
        # `new T[]{a, b}`: tratado como concatenação dos elementos (externo se algum for externo)
        valor = no.child_by_field_name("value")
        return _converter_expr(valor) if valor is not None else Expr("outro", linha, texto)
    if tipo == "array_initializer":
        return Expr("concat", linha, texto, partes=tuple(_converter_expr(c) for c in no.named_children))
    if tipo == "object_creation_expression":
        # `new X(args)` vira uma chamada de nome "new X" (sem receptor), de modo que o
        # motor de fluxo a registre sem alteração. O nome é o último segmento do tipo.
        nome_tipo = _texto(no.child_by_field_name("type")).split("<")[0].split(".")[-1].strip()
        argumentos = no.child_by_field_name("arguments")
        return Expr(
            "chamada", linha, texto, nome=f"new {nome_tipo}",
            args=tuple(_converter_expr(a) for a in argumentos.named_children) if argumentos is not None else (),
        )
    return Expr("outro", linha, texto)


def _texto(no: Node | None) -> str:
    return no.text.decode("utf-8") if no is not None and no.text else ""
