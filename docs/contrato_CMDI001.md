# Contrato da regra CMDI001 (CWE 78)

Versão 0.1.0, escrita **antes** do código (03/11/2026). Implementação em `src/regras/cmdi.py`; testes em `tests/test_cmdi.py`. Regra de **fluxo** sobre o motor existente (`src/fluxo.py`, sem alteração), com a mesma propagação e a mesma limitação linear da SQLI001 (ver `docs/contrato_SQLI001.md`). Base: Javadoc de `Runtime.exec` e `ProcessBuilder`, CWE-78 e OWASP Command Injection. Nada foi derivado do OWASP Benchmark.

## Regra

Sinalizar **possível** injeção de comando quando, dentro de **um único método**, um valor de **fonte externa** alcança, por atribuição, cópia ou concatenação, um **destino** que executa comandos do sistema operacional.

## Fontes

As mesmas da SQLI001: `getParameter`, `getParameterValues`, `getHeader`, `getCookies`, `getQueryString` (chamada com receptor).

## Destinos

| Destino | Argumentos verificados |
|---|---|
| `X.exec(...)` (típico: `Runtime.getRuntime().exec(...)`) | **primeiro** argumento (comando, `String` ou `String[]`); `envp` e `dir` não |
| `new ProcessBuilder(...)` | **todos** os argumentos (programa e parâmetros) |
| `X.command(...)` com argumentos (`ProcessBuilder.command(...)`) | **todos** os argumentos |

O tipo do receptor não é verificado: qualquer método chamado `exec` ou `command` com argumento contaminado é sinalizado (limitação declarada).

## Propagação

Igual à SQLI001, com uma adição de parser: `new T[]{a, b}` e `{a, b}` são tratados como concatenação dos elementos (externo se algum elemento é externo). Um argumento de `exec`/`ProcessBuilder` que seja array montado assim propaga o estado.

## Resultado em cada destino

| Estado do(s) argumento(s) verificado(s) | Resultado |
|---|---|
| algum externo | **achado** CMDI001 |
| nenhum externo, algum desconhecido | **limitação** (`parcial`) |
| todos conhecidos (constantes) | nada |

## Não sinaliza

- Comando constante. Valor externo usado só como `envp`/diretório de `exec`.

## Limitações

- Mesmas da SQLI001: `if`, `for`, `while`, `switch`, `try-with-resources`, `synchronized`, `catch`, `finally` não são analisados (arquivo `parcial`); fluxo entre métodos, campos e parâmetros é desconhecido.
- Lista de argumentos montada por `List.add` e passada a `ProcessBuilder(list)` é desconhecida (limitação).
- **Sanitização/validação** (lista de permissões, escape) não é modelada: qualquer transformação por chamada de método torna o valor desconhecido (limitação), nunca "seguro".
- `Runtime.exec` com valor externo só em `envp`: ignorado.
