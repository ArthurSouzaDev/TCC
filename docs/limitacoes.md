# Regras, construções suportadas e limitações (estado em 12/11/2026)

## Regras
11 regras registradas em `src/regras/` (contrato de cada uma em `docs/contrato_<ID>.md`):

| Tipo | Regras |
|---|---|
| Fluxo (fonte → destino) | SQLI001 (CWE 89), XSS001 (79), CMDI001 (78), PATH001 (22), LDAPI001 (90), XPATH001 (643), TRUST001 (501) |
| Padrão (uso inseguro) | HASH001 (328), WEAKRAND001 (330), CRYPTO001 (327), COOKIE001 (614, ausência de `setSecure(true)`) |

As seções abaixo descrevem primeiro a SQLI001 (recorte original, base do motor de fluxo); as limitações de fluxo valem para todas as regras de fluxo. As regras acrescentadas têm seções próprias no fim. Resultados consolidados: `relatorio_avaliacao.md`.

## SQLI001: fontes e destinos
- Fontes: `getParameter`, `getParameterValues`, `getHeader`, `getCookies`, `getQueryString`.
- Destinos: `execute`, `executeQuery`, `executeUpdate`, `executeLargeUpdate`, `addBatch`, `prepareStatement` (1º argumento).
- Não reconhecidos: `JdbcTemplate` (`query`, `queryForObject`, `update`...), `createQuery`/`createNativeQuery` (JPA/Hibernate) e outros frameworks.

## Construções Java suportadas
Declaração e atribuição de variáveis locais, cópia, concatenação com `+` e `+=`, chamadas de método, `try` sem recursos (corpo linear), parênteses e casts.

**Desde 12/11/2026:** chamadas dentro de `return`, `throw` e de atribuição a campo ou posição de array (`this.x = ...`, `a[0] = ...`) também são analisadas; o valor guardado em campo/array não é acompanhado depois. Lambdas e classes anônimas **não** são analisadas (o corpo roda depois, fora do fluxo linear): se tiverem chamadas, o arquivo vira `parcial` com a limitação "construção 'lambda' não analisada". Antes dessa data, essas construções eram ignoradas **sem aviso**: um destino dentro delas não gerava achado e o arquivo podia sair como `concluido`.

## Limitações conhecidas
1. **Fluxo apenas linear dentro de um método.** `if`, `for`, `while`, `do`, `switch`, `try-with-resources` e `synchronized` não são percorridos: o arquivo vira `parcial` e variáveis escritas lá dentro viram desconhecidas.
2. **Sem análise entre métodos/arquivos**, campos de classe ou parâmetros: valores de lá são desconhecidos.
3. **Ternário, chamadas de método de string (`trim`, `format`...), arrays, coleções e `new`** resultam em valor desconhecido.
4. **Sem análise de tipos:** destinos são reconhecidos só pelo nome do método (possível falso positivo em classes não JDBC com método homônimo).
5. **Fontes e destinos por lista fixa.**
6. **`catch`/`finally` não são analisados**, só invalidam variáveis escritas.
7. **Parcial nunca significa seguro.** Um arquivo `parcial` sem achado não foi concluído como seguro.

## Evidência no Benchmark (OWASP Benchmark 1fa16b8, CWE 89)
Ver `resultados/2026-11-03_avaliacao_final/analise_erros.md`. Em 100 casos: 2 concluídos (2%), 98 parciais; **em 79 deles há ao menos um `if`**, em 14 `while`, em 13 `switch`, em 9 `for`; em 19 o destino `execute` e em 18 `prepareStatement` receberam consulta de origem indeterminada (ternários e métodos auxiliares). Nenhum FP ou FN, porque nenhum caso vulnerável foi concluído: o scanner **não sinalizou nenhum dos 50 casos vulneráveis** (todos parciais). Esse é um resultado negativo real do recorte do TCC 1, não um erro de medição.

## XSS001 (CWE 79) — acrescentado em 03/11/2026
Contrato em `docs/contrato_XSS001.md`; diário e limitações detalhadas em `docs/decisoes/xss.md`.
- Só saída HTML genérica: **não distingue contexto** (atributo, JavaScript, URL, CSS). Um valor escapado para HTML é tratado como seguro mesmo em contexto onde isso não basta.
- Mesmas limitações de fluxo da SQLI001 (linear, um método; `if`/laços/`switch` tornam o arquivo `parcial`).
- Sanitizadores reconhecidos por lista fixa; codificador não reconhecido resulta em valor desconhecido (limitação), não em achado.
- **Evidência no Benchmark (CWE 79, commit 1fa16b8): piloto 0/20 e avaliação final 0/100 concluídos; todos `parcial`.** Na amostra final, `if` em 85 arquivos, `while` em 14, `switch` em 4; escrita na resposta (`getWriter`) de origem indeterminada em 83. TP/FP/TN/FN = 0, métricas indefinidas. A regra só foi verificada nos exemplos rotulados à mão e nos testes.
- Em revisão geral cada regra usa o seu próprio fluxo (fontes e sanitizadores próprios), para que um sanitizador de uma regra não torne seguro um valor perigoso para outra.

## Fases A e B (04/11/2026)
Contratos: `docs/contrato_<ID>.md`; diário, tabelas e decisões: `docs/decisoes/fases_a_b.md`. Resultados na tabela do README.

**Falsos positivos e falsos negativos assumidos (documentados nos contratos e testados):**
- WEAKRAND001 sinaliza qualquer `java.util.Random`, sem distinguir o contexto de uso.
- XPATH001 sinaliza `Pattern.compile(entrada)`; PATH001 sinaliza `new File(x)` mesmo usado só para `getName()`.
- TRUST001 não reconhece sessão HTTP vinda de parâmetro ou campo: falso negativo silencioso.
- HASH001 e CRYPTO001: argumento não literal vira limitação (parcial).
- COOKIE001: `setSecure` dentro de `if`, cookie passado a método auxiliar ou `setSecure` depois de `addCookie` viram limitação, nunca 'seguro'.
- Sem análise de tipos nem de sanitização (exceto XSS001).
- **Regras de fluxo (CMDI, PATH, LDAPI, XPATH, TRUST): cobertura 0% no Benchmark.**

**Necessidades do motor (`src/fluxo.py`), não implementadas:** junção de ramos (`if/else`, `switch`, ternário), propagação por coleções (`list.add`), campo estático qualificado como constante.

**Mudanças no parser (aditivas):** `new X(...)` vira chamada `"new X"`; `Instrucao` ganhou `texto` e `chamadas` (chamadas dentro de `if/for/catch`, sem fluxo); arrays viram concatenação dos elementos.
