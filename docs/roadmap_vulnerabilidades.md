# Roadmap de vulnerabilidades (além de SQL Injection)

Estado em 03/11/2026. **Implementadas (04/11/2026): todas as regras das Fases A, B e C (SQLI001, XSS001, HASH001, WEAKRAND001, CRYPTO001, COOKIE001, CMDI001, PATH001, LDAPI001, XPATH001, TRUST001).** O texto abaixo é o planejamento original; os resultados reais estão no README e em `decisoes/fases_a_b.md`. Hipótese 'padrão cobre mais que fluxo': sustentada na amostra (72% a 100% contra 0% a 2%). Este documento planeja as próximas regras e *não* altera o escopo do TCC 1 (ver `README.md`, "Escopo e limites"): o recorte do plano continua sendo SQL Injection; as demais vulnerabilidades são trabalho do TCC 2 ou depois, e só entram no TCC 1 se o orientador aprovar e houver folga.

## Por que estas vulnerabilidades

Todas têm categoria no OWASP Benchmark (commit `1fa16b84`, `expectedresults-1.2.csv`), o que permite avaliar cada regra com o mesmo avaliador e o mesmo critério (separação desenvolvimento/avaliação, cobertura declarada). Contagens do gabarito:

| Categoria | CWE | Casos | Vulneráveis | Seguros |
|---|---|---|---|---|
| sqli (**implementada**) | 89 | 504 | 272 | 232 |
| xss | 79 | 455 | 246 | 209 |
| cmdi (injeção de comando) | 78 | 251 | 126 | 125 |
| pathtraver (path traversal) | 22 | 268 | 133 | 135 |
| ldapi (injeção LDAP) | 90 | 59 | 27 | 32 |
| xpathi (injeção XPath) | 643 | 35 | 15 | 20 |
| trustbound (violação de limite de confiança) | 501 | 126 | 83 | 43 |
| weakrand (aleatoriedade fraca) | 330 | 493 | 218 | 275 |
| hash (hash fraco) | 328 | 236 | 129 | 107 |
| crypto (criptografia fraca) | 327 | 246 | 130 | 116 |
| securecookie (cookie sem `Secure`) | 614 | 67 | 36 | 31 |

## Dois tipos de regra

| Tipo | Como detecta | Reusa o motor de fluxo? | Custo estimado |
|---|---|---|---|
| **Fluxo (fonte → destino)** | Valor externo alcança um destino perigoso | Sim (`src/fluxo.py`, sem alteração; só novas fontes/destinos) | Médio |
| **Padrão (uso inseguro)** | Chamada de API reconhecida como insegura, com argumento literal | Só as chamadas observadas | Baixo |

Hipótese **não medida**: regras de padrão devem ter cobertura bem maior que as de fluxo no Benchmark, pois não dependem de atravessar `if`/`while`. Só vale como afirmação depois de medir com piloto, como foi feito para SQLI001.

## Fases propostas

### Fase A: regras de padrão (maior retorno por esforço)

| Regra (id sugerido) | CWE | O que sinalizar (a confirmar na documentação OWASP/Java, não no Benchmark) |
|---|---|---|
| WEAKRAND001 | 330 | `java.util.Random` / `Math.random()` em contexto de valor sensível, em vez de `SecureRandom` |
| HASH001 | 328 | `MessageDigest.getInstance` com algoritmo fraco (MD5, SHA-1) |
| CRYPTO001 | 327 | `Cipher.getInstance` com algoritmo/modo fraco (DES, modo ECB) |
| COOKIE001 | 614 | Cookie criado sem `setSecure(true)` (exige detectar **ausência** de chamada; ver "Mudanças de arquitetura") |

### Fase B: regras de fluxo, reaproveitando o motor

| Regra | CWE | Fontes | Destinos |
|---|---|---|---|
| CMDI001 | 78 | as mesmas de SQLI001 | `Runtime.exec`, `ProcessBuilder` |
| PATH001 | 22 | as mesmas | construtores de `File`, `FileInputStream`, `FileOutputStream`, `Paths.get` |
| LDAPI001 | 90 | as mesmas | `DirContext.search` (filtro) |
| XPATH001 | 643 | as mesmas | `XPath.evaluate` / `compile` |
| TRUST001 | 501 | as mesmas | `session.setAttribute` / `putValue` |

Cada uma precisa de: contrato em `docs/contrato_<ID>.md`, exemplos rotulados à mão em `exemplos_dev/`, testes, e piloto/avaliação em amostra disjunta.

### Fase C: XSS (CWE 79) — primeira versão implementada (XSS001)

**Atualização 03/11/2026:** XSS001 trata só saída HTML genérica (sem distinguir contexto), com sanitizadores reconhecidos; no Benchmark: piloto 0/20 e avaliação final 0/100 concluídos (todos `parcial`). Contrato: `docs/contrato_XSS001.md`. O texto abaixo é o plano original.

Exige tratar **contexto de saída** (HTML, atributo, JavaScript) e sanitizadores, não só fonte e destino; por isso fica por último. Destinos prováveis: `response.getWriter().print/println/write/format`. Já estava previsto como trabalho do TCC 2.

## Mudanças de arquitetura necessárias (identificadas, não feitas)

1. **Fontes por regra já existem:** `Regra.fonte()` e `analisar_fluxo(metodo, fontes)`. Em revisão geral, o conjunto de fontes é a união das regras: verificar que uma fonte de uma regra não gera achado em outra.
2. **Regras de ausência (COOKIE001):** `analisar()` recebe as chamadas observadas, mas sem associar objetos. Pode exigir rastrear o objeto `Cookie` por variável.
3. **Literais como argumento:** regras de padrão precisam do texto literal (`"MD5"`); `Expr.texto` já o guarda.
4. **Sem análise de tipos** (limitação já registrada): para `Random`, `Cipher` etc. a regra reconhece pelo nome; avaliar o custo de rastrear o tipo declarado da variável.
5. **Interface:** o seletor de revisão em `app.py` já lê `REGRAS`; novas regras aparecem automaticamente.
6. **Avaliador:** filtra por CWE (`carregar_gabarito(csv, cwe)`) e usa o nome do arquivo como caso; serve a qualquer categoria. Amostra e piloto devem ser feitos **por regra** (hoje `tools/piloto_benchmark.py` está fixo em CWE 89 e precisará de parâmetro).

## Critérios para aceitar uma regra nova

1. Contrato escrito antes (fontes, destinos/padrões, propagação, o que não sinaliza, parciais).
2. Exemplos rotulados à mão em `exemplos_dev/` e testes passando.
3. Piloto no Benchmark com semente fixa, **sem ajustar a regra olhando os casos**; amostra final disjunta.
4. Cobertura, TP/FP/TN/FN e limitações documentadas em `docs/decisoes.md` e `docs/limitacoes.md`, mesmo que o resultado seja ruim.
5. A detecção continua própria e sem IA; a IA só explica achados existentes.

## Ordem sugerida

Fase A (rápida, mede se regras de padrão cobrem mais) → decisão com o orientador → Fase B → Fase C. Se o recorte do TCC 1 for ampliado, começar por HASH001 e WEAKRAND001, que são as mais simples.
