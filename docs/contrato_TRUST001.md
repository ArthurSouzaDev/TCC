# Contrato da regra TRUST001 (CWE 501)

Versão 0.1.0, escrita **antes** do código (03/11/2026). Implementação em `src/regras/trustbound.py`; testes em `tests/test_trustbound.py`. Regra de **fluxo** sobre o motor existente, com a propagação e as limitações da SQLI001 e o critério de limitação por construção da CMDI001. Base: Servlet API (`HttpSession#setAttribute/putValue`), CWE-501 (Trust Boundary Violation) e OWASP Session Management Cheat Sheet. Nada foi derivado do OWASP Benchmark.

## Regra

Sinalizar **possível** violação de limite de confiança quando, dentro de um método, um valor de **fonte externa** (não confiável) é gravado na **sessão HTTP**, onde o restante da aplicação o trata como dado confiável.

## Fontes

As mesmas da SQLI001.

## Destinos

`S.setAttribute(nome, valor)` e `S.putValue(nome, valor)` (2 argumentos) em que o receptor `S` é reconhecido como sessão. São verificados **os dois argumentos** (nome e valor): chave controlada pelo usuário também mistura dados não confiáveis na estrutura de sessão.

### Quando o receptor é uma sessão

- Chamada a `getSession(...)` no próprio receptor (`request.getSession().setAttribute(...)`), ou
- variável local que recebeu o resultado de `getSession(...)` no mesmo método (`HttpSession s = request.getSession(); s.setAttribute(...)`).

Variável de sessão vinda de parâmetro/campo, ou `request.setAttribute(...)`/`ServletContext.setAttribute(...)`, **não** é reconhecida: não é sinalizada e não gera limitação (sem tipos, não dá para saber se é sessão). Isso é uma limitação declarada que causa falsos negativos silenciosos.

## Resultado em cada destino

| Estado de nome/valor | Resultado |
|---|---|
| algum externo | **achado** TRUST001 |
| nenhum externo, algum desconhecido | **limitação** |
| todos constantes | nada |

## Não sinaliza

Gravações constantes; atributos de `request`/contexto; valor externo só lido da sessão.

## Limitações

- As da SQLI001 (linear, um método; chamada a método desconhecido = desconhecido).
- Validação antes de gravar (ex.: `Integer.parseInt`) não é modelada: o valor passa a desconhecido (limitação), não "seguro".
- Receptor de sessão não reconhecido (acima): falso negativo silencioso.
