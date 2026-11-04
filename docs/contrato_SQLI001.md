# Contrato da regra SQLI001 (CWE 89)

Versão 0.1.0. Implementada em `src/regras/sqli.py`; os testes em `tests/test_sqli.py` verificam este contrato.

## Regra

Sinalizar **possível** SQL Injection quando, dentro de **um único método**, um valor vindo de uma **fonte externa reconhecida** alcança, por atribuição, cópia ou concatenação, o **primeiro argumento** (a string SQL) de um **destino reconhecido**.

## Fontes (chamada com receptor)

`getParameter`, `getParameterValues`, `getHeader`, `getCookies`, `getQueryString`.
Ex.: `request.getParameter("id")`. A lista deve ser conferida contra o Benchmark só **depois** de fixar a amostra de avaliação (ver `docs/decisoes.md`).

## Destinos (chamada com receptor e ao menos um argumento)

`execute`, `executeQuery`, `executeUpdate`, `executeLargeUpdate`, `addBatch`, `prepareStatement`.
O tipo do receptor **não** é verificado (não há análise de tipos): qualquer objeto com método de mesmo nome e argumento contaminado é sinalizado. Isso pode gerar falso positivo e é uma limitação declarada.

## Propagação

| Construção | Efeito no estado da variável |
|---|---|
| literal | conhecida |
| `a = fonte` | externa |
| `a = b` | herda o estado de `b` |
| `a = x + y`, `a += y` | externa se qualquer parte for externa; senão desconhecida se alguma parte for; senão conhecida |
| variável nunca atribuída no método (parâmetro, campo) | desconhecida |
| chamada que não é fonte | desconhecida |

**Redefinição:** nova atribuição substitui o estado anterior (`id = "1"` torna `id` conhecida).

## Resultado em cada destino

| Estado da string SQL | Resultado |
|---|---|
| externa | **achado** SQLI001 com fonte, percurso, destino e linhas |
| conhecida | nada |
| desconhecida | **limitação** ("origem da consulta não pôde ser determinada"); arquivo fica `parcial` |

## Não sinaliza

- Consulta constante.
- Valor externo passado só por `setString(...)` e similares a uma consulta constante.

## Análise parcial (nunca vira "seguro")

- `if`, `for`, `while`, `do`, `switch`, `try-with-resources`, `synchronized`: o corpo **não é analisado**; as variáveis atribuídas dentro viram desconhecidas.
- `catch`/`finally`: não analisados; variáveis atribuídas dentro viram desconhecidas. O corpo do `try` (sem recursos) é tratado como linear.
- Chamada de método desconhecido e fluxo vindo de outro método, campo ou parâmetro.

## Estados do relatório por arquivo

`concluido` (sem limitações), `parcial` (há limitações; ausência de achado **não** significa seguro), `erro_parsing`, `nao_suportado` (nenhum método com corpo).
