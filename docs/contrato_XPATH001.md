# Contrato da regra XPATH001 (CWE 643)

Versão 0.1.0, escrita **antes** do código (03/11/2026). Implementação em `src/regras/xpathi.py`; testes em `tests/test_xpathi.py`. Regra de **fluxo** sobre o motor existente, com a propagação e as limitações da SQLI001 e o critério de limitação por construção da CMDI001. Base: Javadoc de `javax.xml.xpath.XPath#evaluate/compile`, CWE-643 e OWASP XPath Injection. Nada foi derivado do OWASP Benchmark.

## Regra

Sinalizar **possível** injeção XPath quando, dentro de um método, um valor de fonte externa alcança a **expressão XPath** avaliada ou compilada.

## Fontes

As mesmas da SQLI001.

## Destinos

`X.evaluate(expressao, ...)` e `X.compile(expressao)` com ao menos um argumento: é verificado o **1º** argumento (a expressão). Os demais (nó/documento, tipo de retorno) não são. Sem análise de tipos: qualquer método `evaluate` ou `compile` com esse formato é tratado como destino (ex.: `Pattern.compile(x)` seria sinalizado: falso positivo conhecido, ver limitações).

## Resultado em cada destino

| Estado da expressão | Resultado |
|---|---|
| externo | **achado** XPATH001 |
| desconhecido | **limitação** |
| constante | nada |

## Não sinaliza

Expressão constante; valor externo apenas como documento/nó (2º argumento) ou em variável resolvida por `XPathVariableResolver` (forma parametrizada, `$var`, não modelada mas também não sinalizada se a expressão é constante).

## Limitações

- As da SQLI001.
- **`compile` é nome genérico**: `Pattern.compile(entradaExterna)` (regex) gera falso positivo. Aceito para manter a regra independente de tipos; o receptor poderia ser filtrado (ex.: excluir `Pattern`), mas não foi para não criar exceções por nome fora da documentação do XPath.
- `selectNodes`/`selectSingleNode` (dom4j, Jaxen), `XQuery` e `XPathExpression.evaluate` sem a expressão como argumento não são destinos.
- Escape/validação não modelados: valor passa a desconhecido (limitação).
