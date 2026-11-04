# Contrato da regra CRYPTO001 (CWE 327)

Versão 0.1.0, escrita **antes** do código (03/11/2026). Implementação em `src/regras/crypto.py`; testes em `tests/test_crypto.py`. Regra de **padrão**, sem fonte externa. Base: documentação do Java Cryptography Architecture (formato `"algoritmo/modo/preenchimento"`; para `SunJCE`, informar só o algoritmo usa o modo padrão `ECB`), CWE-327, OWASP Cryptographic Storage Cheat Sheet e NIST (DES e 3DES descontinuados). Nada foi derivado do OWASP Benchmark.

## Regra

Sinalizar **possível** criptografia fraca quando `Cipher.getInstance(transformacao, ...)` recebe, como **primeiro argumento**, uma transformação que usa algoritmo quebrado/descontinuado ou modo ECB.

## Transformação: `ALG[/MODO[/PREENCHIMENTO]]` (sem diferenciar maiúsculas)

| Condição | Resultado |
|---|---|
| `ALG` em `DES`, `DESede`, `TripleDES`, `RC2`, `RC4`, `ARCFOUR` | **achado** (algoritmo fraco/descontinuado) |
| `MODO` = `ECB` e `ALG` diferente de `RSA` | **achado** (ECB revela padrões do texto claro) |
| só `ALG` = `AES` (sem modo) | **achado** (o provedor padrão assume `AES/ECB/PKCS5Padding`) |
| `AES/CBC/...`, `AES/GCM/...`, `AES/CTR/...`, `ChaCha20...`, `RSA/ECB/OAEP...` | nada |

`RSA/ECB/...` não é sinalizado por ECB: nesse caso "ECB" é só um marcador histórico da API, não modo de bloco.

## Destinos

`getInstance` com receptor `Cipher` ou `javax.crypto.Cipher`. Outros usos de algoritmos fracos (`KeyGenerator`, `SecretKeySpec`, `SecretKeyFactory`) **não** são cobertos nesta versão.

## Como o argumento é resolvido

Igual à HASH001: literal de string, ou variável cuja última atribuição anterior no método é literal e não é escrita por construção opaca. Qualquer outra coisa gera **limitação** (`parcial`), nunca "seguro".

## Não sinaliza

Modos autenticados/seguros (CBC, CTR, GCM) com AES; `Cipher.getInstance` de transformação desconhecida e não fraca (ex.: `"Blowfish"` não está na lista: Blowfish tem bloco de 64 bits, mas não é considerado quebrado em todo contexto; decisão conservadora, declarada).

## Limitações

- Não avalia IV fixo, tamanho de chave, preenchimento inseguro (padding oracle em CBC), nem gerenciamento de chaves.
- Chamadas dentro de `if`/`for`/`catch`... são vistas sem fluxo (como na HASH001).
- Código fora de `method_declaration` não é visto; receptor reconhecido só pelo nome.
- Transformação vinda de parâmetro, campo, propriedade ou chamada vira limitação.
