# Decisões

## 2026-10-20 · Docker
Docker não adotado no TCC 1; reprodutibilidade garantida por venv e dependências fixadas. Dockerfile opcional no M7 se houver folga ou problema de instalação do parser; obrigatório em uma eventual versão web. (Detalhes em `decisoes/docker.md`.)

## 2026-11-03 · Biblioteca de parsing: tree-sitter (`tree-sitter` 0.26.0 + `tree-sitter-java` 0.23.5)
Piloto com `javalang` 0.13.0 e `tree-sitter`, nos 5 exemplos e em um arquivo malformado (`exemplos_dev/06_malformado.java`):

| | javalang | tree-sitter |
|---|---|---|
| Lê os 5 exemplos com linhas corretas | sim | sim |
| Rejeita o malformado | sim (exceção) | sim (`has_error`) |
| Instalação (Windows, Python 3.14) | pip, puro Python | pip, wheel binário, sem compilador |
| Gramática | Java até 8; sem manutenção ativa | Java moderno, mantida |
| Posição (linha) | só em alguns nós | em todos os nós |
| Licença | MIT | MIT |

Escolhido o tree-sitter. O risco de dependência nativa do `docker.md` não se materializou no piloto (wheel disponível); reavaliar no M7. A biblioteca fica isolada em `src/parser_java.py`.

## 2026-11-03 · Ambiguidades do plano resolvidas na implementação
- Sem análise de tipos: destinos SQL são reconhecidos pelo nome do método (ver contrato).
- `try` sem recursos é analisado linearmente; `catch`/`finally` apenas invalidam variáveis que escrevem, sem tornar o arquivo parcial.

## Pendentes
- [ ] Orientador aprovar o recorte (XSS fora, fluxo linear em um método)
- [ ] Modelo de IA (após piloto no M4)
- [ ] Tamanho da amostra final e commit do Benchmark (M3)

## 2026-11-03 · OWASP Benchmark e critério de avaliação
- Benchmark clonado em `dados/benchmark/BenchmarkJava` (fora do Git, ver `.gitignore`), **commit `1fa16b84f77a438a7b7c929f0e67b947b0766861`**. Para reproduzir: `git clone https://github.com/OWASP-Benchmark/BenchmarkJava dados/benchmark/BenchmarkJava` e `git -C dados/benchmark/BenchmarkJava checkout 1fa16b84f77a438a7b7c929f0e67b947b0766861`. Gabarito: `expectedresults-1.2.csv`, filtro CWE 89.
- Critério de contagem do avaliador: achado → positivo previsto (mesmo em arquivo `parcial`, pois o achado existe); sem achado e `concluido` → negativo; sem achado e `parcial`/erro/não suportado → **não avaliado**, só entra na cobertura (nunca é contado como negativo).

## 2026-11-03 · Resultado do piloto no Benchmark: cobertura 0/20
Amostra: 10 vulneráveis + 10 seguros sorteados com semente 42 (`tools/piloto_benchmark.py`; resultados em `resultados/2026-11-03_piloto/`). **Os 20 arquivos ficaram `parcial` sem achado: TP=FP=TN=FN=0, cobertura 0%.**

Causas (contagem de limitações): `if` (23), `while` (3), `switch` (2), `for` (1) e consultas de origem indeterminada (valor passado por método auxiliar ou ternário). Os casos do Benchmark escondem o fluxo atrás de desvios, laços e ternários, e vários usam destinos fora da lista (`JdbcTemplate`).

Isto é o risco "poucos casos do Benchmark dentro do suporte" do plano. As respostas previstas são declarar a cobertura com transparência e discutir o recorte com o orientador. **Nenhuma regra foi alterada para cobrir o piloto**, para preservar a separação entre desenvolvimento e avaliação.

Decisão pendente (do autor): (a) manter o recorte e reportar cobertura ~0% no Benchmark, avaliando as métricas em `exemplos_dev/` e em casos próprios; (b) ampliar o suporte (tratar `if`/ternário de forma conservadora, ou fluxo entre ramos) e reamostrar; (c) trocar o corpus de avaliação por um conjunto compatível com fluxo linear. Atenção: ajustar o scanner olhando os casos do piloto contamina a amostra; se (b), sortear uma amostra nova e disjunta para a avaliação final.

## 2026-11-03 · M4: interpretador de IA
- Implementado com cliente injetável (`src/interpretador_ia.py`); validação de IDs inventados/duplicados, retry limitado, falha da API devolve `status="falha"` e o relatório segue intacto. Testado com cliente falso (5 testes).
- **Não verificado:** a integração real com o Gemini (`cliente_gemini`). A página de documentação consultada trouxe nomes de modelo e endpoint inconsistentes com o esperado; conferir manualmente SDK, saída estruturada, limites e preços antes de usar. Preços/free tier lidos na página (não confirmados): modelos Flash-Lite com camada gratuita; o free tier pode usar os dados para melhorar produtos do Google.
- Modelo de IA: pendente (escolher após piloto com chave real).
