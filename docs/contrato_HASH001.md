# Contrato da regra HASH001 (CWE 328)

Versão 0.1.0, escrita **antes** do código (03/11/2026). Implementação em `src/regras/hash.py`; testes em `tests/test_hash.py`. Regra de **padrão** (uso inseguro de API), sem fonte externa. Base: documentação Java (*Java Security Standard Algorithm Names*, `java.security.MessageDigest`), CWE-328 e OWASP Password/Cryptographic Storage Cheat Sheets. Nada foi derivado de arquivos do OWASP Benchmark.

## Regra

Sinalizar **possível** uso de hash fraco quando, dentro de um método, `MessageDigest.getInstance(algoritmo, ...)` recebe como **primeiro argumento** um nome de algoritmo fraco.

## Algoritmos considerados fracos (comparação sem diferenciar maiúsculas)

`MD2`, `MD4`, `MD5`, `SHA-1`, `SHA1` e `SHA` (em Java, `"SHA"` é alias de SHA-1). Fora da lista (não sinaliza): `SHA-224`, `SHA-256`, `SHA-384`, `SHA-512`, `SHA-512/256`, `SHA3-*`.

## Destinos

- Chamada `getInstance` cujo receptor seja o texto `MessageDigest` ou `java.security.MessageDigest`.
- Complemento (Apache Commons Codec): `DigestUtils.md2/md2Hex/md5/md5Hex/sha/shaHex/sha1/sha1Hex` com receptor `DigestUtils`.

## Como o argumento é resolvido

| Argumento | Resultado |
|---|---|
| literal de string | comparado com a lista |
| variável cuja última atribuição anterior no método é literal, sem construção opaca que a escreva | comparado com a lista |
| qualquer outra coisa (parâmetro, campo, chamada, concatenação) | **limitação** ("algoritmo não pôde ser determinado"); arquivo `parcial` |

## Não sinaliza

- Algoritmos fortes (lista acima).
- `getInstance` de outras classes (`Cipher`, `Mac`, `Signature`...), pois o receptor é conferido pelo texto.

## Limitações

- O **propósito** do hash não é distinguido (checksum, deduplicação x senha): MD5/SHA-1 é sinalizado sempre (possível falso positivo).
- Construções `if`, `for`, `while`, `switch`, `try-with-resources`, `synchronized`, `catch`, `finally` **não têm fluxo analisado**, mas as **chamadas** dentro delas são vistas (o parser as lista) e avaliadas pelo mesmo critério, pois esta regra só precisa de argumentos literais. Um achado dentro de um `if` significa "o uso existe no código", não "é executado". Se o algoritmo vem de uma variável escrita dentro de uma construção, vira limitação.
- Código fora de `method_declaration` (inicializadores, construtores, lambdas) não é visto.
- Receptor reconhecido só pelo nome; `import static`/alias (`getInstance(...)` sem receptor) é ignorado.

## Estados

`concluido`, `parcial`, `erro_parsing`, `nao_suportado`, como na SQLI001.
