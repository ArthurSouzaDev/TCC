# Contrato da regra WEAKRAND001 (CWE 330)

Versão 0.1.0, escrita **antes** do código (03/11/2026). Implementação em `src/regras/weakrand.py`; testes em `tests/test_weakrand.py`. Regra de **padrão**, sem fonte externa. Base: Javadoc de `java.util.Random` ("instances of java.util.Random are not cryptographically secure; consider using SecureRandom"), `Math.random()` (usa um `Random` interno), `ThreadLocalRandom`, CWE-330/CWE-338 e OWASP Cryptographic Storage Cheat Sheet. Nada foi derivado do OWASP Benchmark.

## Regra

Sinalizar **possível** uso de gerador pseudoaleatório **não criptográfico** em um método.

## Sinaliza (achado)

| Construção | Observação |
|---|---|
| `new Random(...)` / `new java.util.Random(...)` | nome do tipo (último segmento) exatamente `Random` |
| `new SplittableRandom(...)` | |
| `Math.random()` | receptor `Math` ou `java.lang.Math` |
| `ThreadLocalRandom.current()` | |

## Não sinaliza

- `new SecureRandom(...)`, `SecureRandom.getInstance(...)`, `UUID.randomUUID()` (apoiado em `SecureRandom`).
- Chamadas `nextInt/nextLong/...` em si: o achado é no **ponto de criação** do gerador.

## Parciais (nunca viram "seguro")

Chamadas `nextInt`, `nextLong`, `nextDouble`, `nextFloat`, `nextBoolean`, `nextGaussian`, `nextBytes` cujo receptor é uma variável/expressão **sem origem conhecida no método** (parâmetro, campo, retorno de outro método) geram **limitação**: não dá para saber se o gerador é seguro. A origem é conhecida quando a variável recebe, no mesmo método, `new Random/SplittableRandom/SecureRandom` ou `SecureRandom.getInstance(...)`, ou `ThreadLocalRandom.current()`. Variável escrita dentro de construção não analisada vira origem desconhecida.
Efeito colateral aceito: `Scanner.nextInt()` etc. com receptor de origem desconhecida também vira limitação (tipo não é verificado).

## Limitações declaradas

- **O contexto de uso não é distinguido.** CWE-330 só é vulnerabilidade quando o valor é sensível (token, senha, identificador de sessão, chave). Qualquer `Random` é sinalizado, mesmo para sorteio de cor ou jitter: possível falso positivo, assumido.
- Chamadas dentro de `if`/`for`/`catch`... são vistas sem fluxo (como na HASH001).
- Geradores criados em campos, inicializadores ou construtores não são vistos; o uso posterior em método vira limitação (acima).
- Sem análise de tipos: reconhecimento só pelo nome do tipo.
