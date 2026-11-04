# Contrato da regra COOKIE001 (CWE 614)

Versão 0.1.0, escrita **antes** do código (03/11/2026). Implementação em `src/regras/cookie.py`; testes em `tests/test_cookie.py`. Regra de padrão **por ausência**: sinaliza a falta de `setSecure(true)`. Base: Servlet API (`javax.servlet.http.Cookie#setSecure`: "Indicates to the browser whether the cookie should only be sent using a secure protocol, such as HTTPS"), CWE-614 e OWASP Session Management Cheat Sheet (atributo `Secure`). Nada foi derivado do OWASP Benchmark.

## Regra

Sinalizar **possível** cookie sem atributo `Secure` quando, dentro de um método, um objeto `Cookie` é enviado com `X.addCookie(c)` sem que `c.setSecure(true)` tenha sido chamado **antes**, em sequência linear.

## Rastreamento do objeto

Por **variável local** do método (não há análise de tipos nem de aliases). Uma variável passa a ser rastreada quando recebe `new Cookie(...)` (também `new javax.servlet.http.Cookie` / `jakarta...`; o tipo é reconhecido pelo último segmento do nome, `Cookie`).

Estado da variável a cada ponto:

| Evento | Efeito |
|---|---|
| `c = new Cookie(...)` | rastreada, `Secure` não definido |
| `c.setSecure(true)` (literal `true`, em sequência linear) | `Secure` ligado |
| `c.setSecure(false)` | `Secure` desligado |
| `c.setSecure(<outra expressão>)` | indeterminado |
| `c.setSecure(true)` dentro de `if`/`for`/`catch`... | **condicional** (indeterminado) |
| `c` passado como argumento a outra chamada (que não seja `addCookie`), copiado (`d = c`) ou reatribuído, ou escrito dentro de construção não analisada | **escapou** (indeterminado) |
| `c.setSecure(true)` **depois** de `addCookie(c)` | indeterminado (depende do contêiner quando o cabeçalho é montado) |

## Resultado em cada `addCookie(arg)` (um argumento)

| `arg` | Resultado |
|---|---|
| variável rastreada com `Secure` ligado | nada |
| variável rastreada com `Secure` não definido ou desligado, sem escape | **achado** COOKIE001 |
| `new Cookie(...)` inline | **achado** (não há onde chamar `setSecure`) |
| variável rastreada em estado indeterminado, variável não rastreada (parâmetro, campo, vinda de `getCookies`), ou outra expressão | **limitação** (`parcial`) |

`addCookie` dentro de construção não analisada (`if`, `for`...) é visto sem fluxo; se o argumento é `new Cookie(...)` inline, é achado; se é variável criada fora da construção, aplica-se o estado da variável no início da construção; se criada dentro dela, limitação.

## Não sinaliza

- Cookies com `setSecure(true)` antes de `addCookie`.
- Cookies definidos por `response.setHeader("Set-Cookie", ...)`/`addHeader`: **fora do escopo** (nenhum julgamento, nem limitação).

## Limitações declaradas

- Não verifica se a conexão é HTTPS nem se o contêiner/servidor impõe `Secure` (configuração `web.xml` `<cookie-config><secure>`): pode haver falso positivo se a proteção está na configuração.
- Sem aliases além de uma cópia simples, sem rastreio entre métodos, sem análise de tipos.
- Cookie criado e configurado dentro de um `if`/`for` aparece como limitação, não como achado.
