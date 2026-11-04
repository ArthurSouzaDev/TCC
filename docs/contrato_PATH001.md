# Contrato da regra PATH001 (CWE 22)

Versão 0.1.0, escrita **antes** do código (03/11/2026). Implementação em `src/regras/pathtraver.py`; testes em `tests/test_pathtraver.py`. Regra de **fluxo** sobre o motor existente, com a propagação e as limitações da SQLI001 e o critério de limitação por construção descrito em `docs/contrato_CMDI001.md` (só é limitação a construção não analisada que esconde um destino da regra). Base: documentação de `java.io.File`, `java.nio.file.Paths`/`Path`, CWE-22 e OWASP Path Traversal. Nada foi derivado do OWASP Benchmark.

## Regra

Sinalizar **possível** path traversal quando, dentro de um método, um valor de fonte externa alcança o caminho de um arquivo.

## Fontes

As mesmas da SQLI001 (`getParameter`, `getParameterValues`, `getHeader`, `getCookies`, `getQueryString`).

## Destinos (todos os argumentos de cada chamada são verificados)

| Destino | Observação |
|---|---|
| `new File(...)` | inclusive `new File(pai, filho)` |
| `new FileInputStream(...)`, `new FileOutputStream(...)`, `new FileReader(...)`, `new FileWriter(...)`, `new RandomAccessFile(...)` | primeiro argumento (caminho/arquivo); em `RandomAccessFile` o 2º é o modo e não é verificado |
| `Paths.get(...)`, `Path.of(...)` | todos os argumentos |

O nome do tipo é o último segmento (`java.io.File` e `File` são iguais). Sem análise de tipos.

## Resultado em cada destino

| Estado dos argumentos verificados | Resultado |
|---|---|
| algum externo | **achado** PATH001 |
| nenhum externo, algum desconhecido | **limitação** |
| todos conhecidos | nada |

Um `new FileInputStream(new File(x))` com `x` externo gera achado no `new File(x)`; o `FileInputStream` externo vê um argumento desconhecido (a criação de `File` não propaga o estado) e gera só limitação. Isso é conservador, não duplica o achado.

## Não sinaliza

- Caminhos constantes.
- Normalização/validação (`getCanonicalPath` + `startsWith`, `FilenameUtils.getName`, `Path.normalize`): **não é modelada**. Qualquer chamada de método sobre o valor o torna desconhecido (limitação), nunca "seguro".

## Limitações

- As da SQLI001 (fluxo linear em um método; fluxo entre métodos, campos e parâmetros desconhecido).
- `Files.*` (`readAllBytes`, `newInputStream`...), `getResourceAsStream` e `ServletContext.getRealPath` não são destinos nesta versão.
- **`new File(x)` sozinho não acessa o disco**: um `File` construído com valor externo só para extrair o nome (`getName()`) é sinalizado (possível falso positivo, assumido por seguir o roadmap).
- Sem análise de tipos: um método próprio chamado `File(...)` não existe, mas uma classe `File` de outro pacote seria sinalizada.
