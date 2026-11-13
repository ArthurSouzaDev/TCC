# Relatório de avaliação no OWASP Benchmark (gerado por `tools/relatorio_avaliacao.py`)

Benchmark: commit `1fa16b84f77a438a7b7c929f0e67b947b0766861`. Amostras por regra, semente fixa; a avaliação final é disjunta do piloto.
Precisão, recall e F1 são calculados **só sobre os casos avaliados** (achado, ou arquivo concluído sem achado); parciais e falhas ficam fora e entram apenas na cobertura. `n/d` = indefinido (nenhum caso avaliado).

| Regra | CWE | Fase | Semente | Casos | TP | FP | TN | FN | Avaliados | Cobertura | Precisão | Recall | F1 | Taxa FP | Pasta |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| SQLI001 | 89 | final | 2026 | 100 | 0 | 0 | 2 | 0 | 2 | 0.02 | n/d | n/d | n/d | 0.00 | `2026-11-03_avaliacao_final` |
| CMDI001 | 78 | final | 2027 | 100 | 0 | 0 | 0 | 0 | 0 | 0.00 | n/d | n/d | n/d | n/d | `2026-11-03_cmdi001_avaliacao_final` |
| CMDI001 | 78 | final (v1, descartada) | 2026 | 100 | 0 | 0 | 0 | 0 | 0 | 0.00 | n/d | n/d | n/d | n/d | `2026-11-03_cmdi001_avaliacao_final_v1` |
| CMDI001 | 78 | piloto | 42 | 20 | 0 | 0 | 0 | 0 | 0 | 0.00 | n/d | n/d | n/d | n/d | `2026-11-03_cmdi001_piloto` |
| CMDI001 | 78 | piloto (v1, descartada) | 42 | 20 | 0 | 0 | 0 | 0 | 0 | 0.00 | n/d | n/d | n/d | n/d | `2026-11-03_cmdi001_piloto_v1` |
| COOKIE001 | 614 | final | 2026 | 40 | 20 | 0 | 20 | 0 | 40 | 1.00 | 1.00 | 1.00 | 1.00 | 0.00 | `2026-11-03_cookie001_avaliacao_final` |
| COOKIE001 | 614 | piloto | 42 | 20 | 10 | 0 | 10 | 0 | 20 | 1.00 | 1.00 | 1.00 | 1.00 | 0.00 | `2026-11-03_cookie001_piloto` |
| CRYPTO001 | 327 | final | 2026 | 100 | 36 | 0 | 39 | 0 | 75 | 0.75 | 1.00 | 1.00 | 1.00 | 0.00 | `2026-11-03_crypto001_avaliacao_final` |
| CRYPTO001 | 327 | piloto | 42 | 20 | 6 | 0 | 9 | 0 | 15 | 0.75 | 1.00 | 1.00 | 1.00 | 0.00 | `2026-11-03_crypto001_piloto` |
| HASH001 | 328 | final | 2026 | 100 | 36 | 0 | 36 | 0 | 72 | 0.72 | 1.00 | 1.00 | 1.00 | 0.00 | `2026-11-03_hash001_avaliacao_final` |
| HASH001 | 328 | piloto | 42 | 20 | 7 | 0 | 7 | 0 | 14 | 0.70 | 1.00 | 1.00 | 1.00 | 0.00 | `2026-11-03_hash001_piloto` |
| HASH001 | 328 | piloto (v1, descartada) | 42 | 20 | 6 | 0 | 0 | 0 | 6 | 0.30 | 1.00 | 1.00 | 1.00 | n/d | `2026-11-03_hash001_piloto_v1` |
| LDAPI001 | 90 | final | 2026 | 40 | 0 | 0 | 0 | 0 | 0 | 0.00 | n/d | n/d | n/d | n/d | `2026-11-03_ldapi001_avaliacao_final` |
| LDAPI001 | 90 | piloto | 42 | 10 | 0 | 0 | 0 | 0 | 0 | 0.00 | n/d | n/d | n/d | n/d | `2026-11-03_ldapi001_piloto` |
| PATH001 | 22 | final | 2026 | 100 | 0 | 0 | 0 | 0 | 0 | 0.00 | n/d | n/d | n/d | n/d | `2026-11-03_path001_avaliacao_final` |
| PATH001 | 22 | piloto | 42 | 20 | 0 | 0 | 0 | 0 | 0 | 0.00 | n/d | n/d | n/d | n/d | `2026-11-03_path001_piloto` |
| SQLI001 | 89 | piloto | 42 | 20 | 0 | 0 | 0 | 0 | 0 | 0.00 | n/d | n/d | n/d | n/d | `2026-11-03_piloto` |
| TRUST001 | 501 | final | 2026 | 60 | 0 | 0 | 0 | 0 | 0 | 0.00 | n/d | n/d | n/d | n/d | `2026-11-03_trust001_avaliacao_final` |
| TRUST001 | 501 | piloto | 42 | 20 | 0 | 0 | 0 | 0 | 0 | 0.00 | n/d | n/d | n/d | n/d | `2026-11-03_trust001_piloto` |
| WEAKRAND001 | 330 | final (substituída por `2026-11-12_weakrand001_avaliacao_final_parser_v2`) | 2026 | 100 | 50 | 0 | 44 | 0 | 94 | 0.94 | 1.00 | 1.00 | 1.00 | 0.00 | `2026-11-03_weakrand001_avaliacao_final` |
| WEAKRAND001 | 330 | piloto | 42 | 20 | 10 | 0 | 9 | 0 | 19 | 0.95 | 1.00 | 1.00 | 1.00 | 0.00 | `2026-11-03_weakrand001_piloto` |
| XPATH001 | 643 | final | 2026 | 20 | 0 | 0 | 0 | 0 | 0 | 0.00 | n/d | n/d | n/d | n/d | `2026-11-03_xpath001_avaliacao_final` |
| XPATH001 | 643 | piloto | 42 | 10 | 0 | 0 | 0 | 0 | 0 | 0.00 | n/d | n/d | n/d | n/d | `2026-11-03_xpath001_piloto` |
| XSS001 | 79 | final | 2026 | 100 | 0 | 0 | 0 | 0 | 0 | 0.00 | n/d | n/d | n/d | n/d | `2026-11-03_xss_avaliacao_final` |
| XSS001 | 79 | piloto | 42 | 20 | 0 | 0 | 0 | 0 | 0 | 0.00 | n/d | n/d | n/d | n/d | `2026-11-03_xss_piloto` |
| WEAKRAND001 | 330 | final (parser v2, 12/11) | 2026 | 100 | 50 | 0 | 41 | 0 | 91 | 0.91 | 1.00 | 1.00 | 1.00 | 0.00 | `2026-11-12_weakrand001_avaliacao_final_parser_v2` |

**Ressalvas:** ver `docs/limitacoes.md` e `docs/decisoes/fases_a_b.md` (HASH001 e CMDI001 foram ajustadas após o piloto; critérios de limitação diferem entre regras). Em 12/11/2026 o parser passou a analisar `return`, `throw`, atribuição a campo/array e a sinalizar lambdas; a reexecução de todas as amostras só mudou a avaliação final da WEAKRAND001 (3 casos seguros passaram de concluído a parcial), refeita na mesma amostra (`docs/decisoes.md`).
