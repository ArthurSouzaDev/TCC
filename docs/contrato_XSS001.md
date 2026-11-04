# Contrato da regra XSS001 (CWE 79)

Versão 0.1.0. Escrito **antes** da implementação (03/11/2026). Implementação prevista em `src/regras/xss.py`; os testes em `tests/test_xss.py` verificam este contrato. Decisão e diário em `docs/decisoes/xss.md`.

Fontes, destinos e sanitizadores foram definidos a partir da documentação da Servlet API (`ServletRequest`, `HttpServletRequest`, `ServletResponse`, `java.io.PrintWriter`) e das recomendações da OWASP (XSS Prevention Cheat Sheet; OWASP Java Encoder; ESAPI). **Nenhum arquivo do OWASP Benchmark foi consultado para escrever ou ajustar esta regra.**

## Regra

Sinalizar **possível** Cross-Site Scripting refletido quando, dentro de **um único método**, um valor vindo de uma **fonte externa reconhecida** alcança, por atribuição, cópia ou concatenação, um argumento de **escrita na resposta HTTP** (destino reconhecido) **sem passar por um sanitizador reconhecido**.

## Fontes (chamada com receptor)

Todas de `javax.servlet.ServletRequest` / `HttpServletRequest`:

`getParameter`, `getParameterValues`, `getParameterMap`, `getHeader`, `getHeaders`, `getCookies`, `getQueryString`, `getRequestURI`, `getRequestURL`, `getPathInfo`, `getPathTranslated`.

`getRequestURI`/`getPathInfo`/`getQueryString` entram porque a documentação da Servlet API informa que podem conter dados enviados pelo cliente.

## Destinos (escritas na resposta)

Chamada de método com receptor que seja **um escritor da resposta**, isto é:

- a chamada `getWriter()` ou `getOutputStream()` (ex.: `response.getWriter().println(x)`); ou
- uma variável local atribuída **uma única vez** no método com o resultado de `getWriter()`/`getOutputStream()` (ex.: `PrintWriter out = response.getWriter(); out.print(x);`).

Métodos de escrita e argumentos verificados:

| Método | Argumentos verificados |
|---|---|
| `print`, `println`, `write`, `append` | primeiro argumento |
| `format`, `printf` | todos os argumentos |

O receptor é identificado **pela origem** (resultado de `getWriter`), não pelo nome da variável nem pelo tipo (não há análise de tipos). Por isso `System.out.println(x)` e `StringBuilder.append(x)` **não** são destinos. Em contrapartida, um escritor recebido como parâmetro, campo ou `JspWriter out` implícito **não é reconhecido** (falso negativo declarado).

## Sanitizadores reconhecidos

Chamada com receptor cujo nome é de um codificador de saída **HTML** documentado; o resultado da chamada passa a ser **conhecido**, qualquer que seja o argumento:

- OWASP Java Encoder: `forHtml`, `forHtmlContent`, `forHtmlAttribute`, `forHtmlUnquotedAttribute`
- ESAPI `Encoder`: `encodeForHTML`, `encodeForHTMLAttribute`
- Apache Commons Text/Lang `StringEscapeUtils`: `escapeHtml`, `escapeHtml3`, `escapeHtml4`
- Spring `HtmlUtils`: `htmlEscape`

**Não** são reconhecidos como sanitizadores: codificadores de JavaScript, URL, CSS e XML (`encodeForJavaScript`, `forJavaScript`, `encodeForURL`, `escapeXml`...), `replace`/`replaceAll` e métodos próprios (`limpar(...)`). Como qualquer chamada que não é fonte nem sanitizador, o resultado é valor **desconhecido**: a escrita vira limitação (arquivo `parcial`), nunca "seguro" nem achado. Já a concatenação de um valor externo com um valor sanitizado continua externa e é sinalizada.

## Propagação

Igual à da SQLI001 (motor de fluxo genérico) com um acréscimo: o resultado de um sanitizador é **conhecido**.

| Construção | Efeito no estado da variável |
|---|---|
| literal | conhecida |
| `a = fonte` | externa |
| `a = b` | herda o estado de `b` |
| `a = x + y`, `a += y` | externa se qualquer parte for externa; senão desconhecida se alguma parte for; senão conhecida |
| `a = sanitizador(...)` | conhecida |
| variável nunca atribuída no método (parâmetro, campo) | desconhecida |
| chamada que não é fonte nem sanitizador | desconhecida |

**Redefinição:** nova atribuição substitui o estado anterior.

## Resultado em cada destino

| Estado do argumento verificado | Resultado |
|---|---|
| externa | **achado** XSS001 com fonte, percurso, destino e linhas |
| conhecida (constante, redefinida ou sanitizada) | nada |
| desconhecida | **limitação** ("origem do valor escrito em ... não pôde ser determinada"); arquivo fica `parcial` |

Se o mesmo destino tiver argumento externo e outro desconhecido, vale o achado.

## Não sinaliza

- Escrita de constante ou de valor passado por sanitizador HTML reconhecido.
- Variável redefinida com valor constante antes da escrita.
- Escritas em `System.out`, `System.err`, `StringBuilder` e qualquer receptor que não seja um escritor da resposta.

## Análise parcial (nunca vira "seguro")

Mesmas regras da SQLI001: `if`, `for`, `while`, `do`, `switch`, `try-with-resources`, `synchronized` não são percorridos (variáveis atribuídas dentro viram desconhecidas); `catch`/`finally` não são analisados; o corpo de `try` sem recursos é linear. Chamada de método desconhecido, ternário, métodos de `String` (`trim`, `toLowerCase`...), arrays, coleções, parâmetros e campos resultam em valor desconhecido.

## Limitações de contexto de saída (declaradas)

Esta versão trata a saída como **HTML genérico**. **Não distingue** se o valor é escrito em contexto de conteúdo HTML, de atributo (com ou sem aspas), de JavaScript, de URL, de CSS ou de comentário. Consequências:

1. Um valor externo escrito sem sanitizador é sinalizado em qualquer contexto (correto na prática, pois nenhum contexto é seguro sem codificação).
2. Um valor passado por **qualquer** codificador HTML reconhecido é tratado como seguro, **mesmo que o contexto real exija outro codificador** (ex.: `forHtml` em atributo não delimitado, ou dentro de `<script>`). Isto pode gerar **falso negativo**.
3. O `Content-Type` da resposta não é considerado (`text/plain` com valor externo seria sinalizado: possível falso positivo).
4. XSS armazenado e baseado em DOM não são tratados (só fluxo refletido, dentro de um método).
5. Sem análise de tipos: um método `print`/`write` de outro objeto só é sinalizado se o receptor vier de `getWriter()`/`getOutputStream()`.
