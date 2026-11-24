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

## 2026-11-03 · M5: interface e avaliação final do scanner
- `app.py` (Streamlit) implementado: selecionar código, revisão geral/dedicada, relatório, pedir explicação, exportar JSON/CSV. Modo sem API verificado por teste (`tests/test_app.py`).
- Integração Gemini: o schema do Pydantic (`additionalProperties`) é recusado pela API; usado schema simples em `SCHEMA_GEMINI`, validação estrita continua local. Com a correção a requisição é aceita, mas a chamada retorna **403: "free tier is not available for this project"** (modelo `gemini-3.8-flash` do `.env`). É preciso ativar billing no projeto da chave, ou usar chave de outro projeto/outro modelo. Plano: "testar outro modelo por API; o scanner segue sem IA".
- Avaliação final do scanner (amostra fixada: 50 vulneráveis + 50 seguros, semente 2026, disjunta do piloto; `resultados/2026-11-03_avaliacao_final/`): **cobertura 2% (2/100 concluídos, ambos TN); 98 parciais**. TP=FP=FN=0; precisão, recall e F1 indefinidos. Nenhuma regra foi ajustada com base nesses casos.
- Revisão humana da IA (20 relatórios): **não feita**, bloqueada pela API e porque o Benchmark gerou 0 achados; só `exemplos_dev` tem achado.

## 2026-11-03 · Registro de erros e tentativas (API Gemini)
Cronologia, para o texto do TCC e para não repetir tentativas:

| # | Tentativa | Resultado | Causa / ação |
|---|---|---|---|
| 1 | `gemini-3.8-flash`, `response_schema=RespostaIA` (Pydantic) | 400 INVALID_ARGUMENT: `Unknown name "additional_properties"` | O modelo Pydantic usa `extra="forbid"`, que gera `additionalProperties`; a API recusa. **Correção:** `SCHEMA_GEMINI` simples em `src/interpretador_ia.py`; validação estrita segue local (`RespostaIA`). |
| 2 | `gemini-3.8-flash`, schema simples | 403 PERMISSION_DENIED: "free tier is not available for this project" | Restrição do **projeto** da chave (exige billing), não do modelo. |
| 3 | `gemini-3.5-flash` (usuário trocou no `.env`) | Mesmo 403, ~0,5 s | Confirma que a causa é o projeto/billing. Trocar de modelo não resolve. |

Outros erros e ocorrências do dia:
- Comando de shell com heredocs aninhados falhou com "unexpected EOF" e não gravou nada; refeito com a ferramenta de escrita (sem perda).
- Consulta à documentação do Gemini (`ai.google.dev`) redirecionou para `aistudio.google.com` e trouxe nomes de modelo e endpoint inconsistentes (`interactions.create`); não foi usada como fonte para fixar o SDK. O SDK efetivamente usado é `google-genai` 2.34.0, validado por execução real (requisição aceita).
- O snapshot inicial indicava a branch `ArthurSouzaDev/staghorn`, mas a worktree estava em `ArthurSouzaDev/login-flow`; a branch `staghorn` não existia. Confirmado com o usuário e criada a partir de `login-flow` (mesmo commit base `82cf7d5`).
- Caminhos temporários (`%TEMP%`) apareciam nos relatórios do piloto; corrigido usando `resultados/tmp/amostra_piloto` (fora do Git).
- `exemplos_dev/01_concatenado.java` tinha o rótulo da fonte na linha errada (6 em vez de 7); corrigido.

**Estado:** chamada real à IA ainda não obteve resposta; explicações reais e revisão humana da IA permanecem pendentes até haver billing ou chave de outro projeto.

## 2026-11-03 · API Gemini validada (causa do 403 encontrada)
- **Causa dos erros 2 e 3 da tabela acima:** a chave pertencia a uma conta/projeto **free** incorreta. Após o usuário trocar para a conta **PRO**, a autenticação passou.
- 4 · `gemini-3.8-flash`, 1 tentativa: **503 UNAVAILABLE** ("high demand"), 12,6 s. Erro transitório do servidor, não de configuração.
- 5 · `gemini-3.8-flash`, 3 tentativas com espera de 5 s: 503 nas três (50 s no total). O comportamento de falha segura funcionou (status `falha`, relatório intacto).
- 6 · `gemini-3.5-flash`, 1 tentativa: **OK em 7,1 s**. Uma explicação para F-0001 (`exemplos_dev/01_concatenado.java`), ID válido, sem rejeitadas, correção sugerida com `PreparedStatement`. Registro bruto: `resultados/2026-11-03_piloto_ia/interpretacao_gemini-3.5-flash.json`.
- **Decisão:** usar `gemini-3.5-flash` enquanto o 3.8 estiver sobrecarregado (a escolha final do modelo segue pendente para o piloto de interpretação do M4, com mais casos). O `.env` do usuário ainda aponta para `gemini-3.8-flash`.
- Observação: o texto saiu com acentos corrompidos apenas no terminal do Windows (cp1252); o JSON gravado está em UTF-8 correto.
- Verificação adicional pendente: o piloto tem 1 achado só; a qualidade das explicações precisa ser avaliada em mais relatórios (M5, revisão humana), o que depende de casos com achados (ver cobertura de 2%).

## 2026-11-03 · M6: análise de erros, documentação e README
- `tools/analise_erros.py` classifica as limitações da execução; saída em `resultados/2026-11-03_avaliacao_final/analise_erros.md`. Resultado: 98 parciais; `if` aparece em 79 arquivos e é a primeira limitação em 75; `while` 14, `switch` 13, `for` 9; destinos com consulta de origem indeterminada em `execute` (19), `prepareStatement` (18), `executeUpdate` (11), `addBatch` (10).
- **Achado importante:** o scanner não sinalizou nenhum dos 50 casos vulneráveis da amostra (todos parciais). Não há FP/FN porque nenhum caso foi concluído como negativo errado. É resultado do recorte, não bug de medição, e vai para o texto do TCC como limitação principal.
- Novo `docs/limitacoes.md` (regras, fontes, destinos, construções suportadas, limitações). README atualizado (estado, stack, instruções reais de instalação/execução, como reproduzir a avaliação).
- Ainda **sem** decisão do orientador sobre o recorte. Corte de escopo previsto no plano ainda não aplicado.

## 2026-11-03 · Roadmap de novas vulnerabilidades
- Criado `docs/roadmap_vulnerabilidades.md`: 10 vulnerabilidades além de SQL Injection, todas com categoria no OWASP Benchmark (contagens extraídas do `expectedresults-1.2.csv`), em fases: A (regras de padrão: CWE 330, 328, 327, 614), B (fluxo reaproveitando `fluxo.py`: CWE 78, 22, 90, 643, 501) e C (XSS, CWE 79).
- **Não altera o escopo do TCC 1** (continua só SQLI001; XSS e demais são TCC 2, a confirmar com o orientador). README e `docs/estrutura.md` atualizados para apontar o roadmap.
- Hipótese registrada, **não medida**: regras de padrão devem ter cobertura maior que as de fluxo no Benchmark. Precisa de piloto antes de ser afirmada.
- Mudanças de arquitetura identificadas e não feitas: regras de ausência (COOKIE001), rastrear objeto por variável, tipos, parametrizar `tools/piloto_benchmark.py` por CWE.
- Pendente: decidir com o orientador se alguma regra da Fase A entra no TCC 1 (poderia mitigar a cobertura de 2%).

## 2026-11-03 · M7: instalação limpa (validada por agente independente)
Um agente separado clonou o repositório (`git clone --branch ArthurSouzaDev/staghorn`) em pasta nova e seguiu só o README, sem `.env`, em Windows 11 com Python 3.14.0.

| Etapa | Resultado | Tempo |
|---|---|---|
| clone | OK | 0,5 s |
| venv + `pip install -r requirements.txt` (caminho curto) | OK, 0 avisos | 13 s + 119 s |
| scanner CLI em `exemplos_dev/` | OK (4 concluídos, 1 parcial, 1 erro de parsing, 1 achado) | 1 s |
| `pytest` | 27 passed | 2,7 s |
| Streamlit sem `.env` | sobe; `/_stcore/health` = ok (interface **não** aberta em navegador) | ~12 s |

Problemas encontrados e tratamento:
1. **Média:** em caminho de instalação longo (~150+ caracteres), `pip install` falhou com `WinError 206` (limite de 260 caracteres do Windows, em arquivos do Streamlit). Corrigido no README: clonar perto da raiz ou habilitar Long Paths.
2. `python` em vez de `.venv\Scripts\python.exe` nos comandos do Benchmark. Corrigido.
3. Sumário com âncora quebrada e tabela de Stack/estrutura desatualizadas no README. Corrigido.
4. `resultados/minha_execucao/` aparecia como não rastreado. README passa a usar `resultados/tmp/` (já ignorado) e `.gitignore` ganhou a pasta antiga.
5. `tools/analise_erros.py` dava traceback sem a pasta de entrada. Agora mostra mensagem de uso.
6. Acentos quebrados no terminal cp1252 e versão do Python não declarada. README agora cita `PYTHONUTF8=1` e Python 3.14.0 (única versão testada).

Não encontrado: arquivos faltando no clone, dependências fora do `requirements.txt`, caminhos absolutos no código, testes dependentes de arquivos ignorados.
**Não verificado:** os comandos de avaliação do Benchmark (clone de ~5.700 arquivos) não foram executados no ambiente limpo; as correções acima não foram revalidadas em nova instalação limpa (verificado apenas: 27 testes passando e mensagem do `analise_erros.py`).

## 2026-11-03 · Plano de Marcos TCC 1.1 e demonstração
- Criado `docs/Plano_de_Marcos_TCC1.1.md` (M7 a M12, ~84 h até 15/12) incorporando as Fases A, B e C do roadmap, **condicionado à aprovação do orientador**; sem aprovação até 10/11, M8 a M10 não começam. O PDF original não foi alterado.
- Criado `docs/demonstracao.md` (roteiro de 8 min, plano B) e `demo/` com um caso não suportado (`if`, vulnerável de verdade e mesmo assim `parcial`) e um `nao_suportado`. A cronometragem real com a pessoa apresentando **não foi feita**.
- Orquestração: um agente independente validou a instalação limpa; o orquestrador corrigiu os achados.

## 2026-11-03 · Guia de execução e inconsistências corrigidas
- Um agente criou `docs/como_executar.md`, executando cada comando (27 testes, scanner em `exemplos_dev/` e `demo/`, piloto e análise do Benchmark). **Não verificado pelo agente:** a interface Streamlit aberta em navegador e cada botão (o comando de encerrar o servidor foi bloqueado pelo classificador de permissão, e a verificação foi abandonada sem deixar servidor rodando) e a chamada real à IA.
- Inconsistências que o agente encontrou e que foram tratadas:
  1. README mandava rodar `piloto_benchmark.py` sem `--regras` (agora obrigatório, desde o refactor `529f0f9`): README corrigido (`--cwe 89 --regras SQLI001`).
  2. `resultados/2026-11-03_avaliacao_final/metricas.json` e o piloto têm o formato antigo (`benchmark_total_cwe89`, sem `cwe`/`regras`): **mantidos como foram gerados** (resultado original preservado; só os novos usam o formato atual).
  3. `--regras` com id inexistente dava traceback: agora mensagem de erro e saída 2.
  4. README com estado desatualizado e relatório "ilustrativo" divergente do real: estado atualizado; exemplo agora é a saída real do scanner.
  5. `docs/estrutrura.md` (erro de digitação) renomeado para `docs/estrutura.md`, com referências atualizadas.
  7. Erro de parsing com trecho vazio (`erro de sintaxe na linha 3: ''`): agora mostra a linha do erro.
- Pendente (item 6 do agente): cada regra nova exige uma linha em `src/regras/__init__.py`; as branches paralelas (XSS e demais regras) vão conflitar nessa linha no merge. Será resolvido manualmente na integração.

## 2026-11-03 · XSS antecipado para o TCC 1.1 (decisão do autor) — integração
- O autor decidiu implementar XSS agora, em vez de deixar para o TCC 2. **Decisão, motivos, riscos, alternativas e diário completo em `docs/decisoes/xss.md`** (escrito pelo agente que implementou; leia lá).
- Entregue por agente em worktree isolada e integrado por merge (`aad6cc6`): `src/regras/xss.py`, `docs/contrato_XSS001.md`, `exemplos_dev/xss/` (5 exemplos), `tests/test_xss.py` (14 testes), gancho genérico `Regra.sanitizador` no motor, e o scanner passou a rodar **um fluxo por regra**. Total: 40 testes passando (verificado após o merge).
- Resultado no Benchmark: **cobertura 0%** (piloto 0/20, final 0/100), pior que a SQLI001 (2%). Regra não foi ajustada após o piloto.
- Problemas do agente registrados: a worktree nasceu de um commit antigo (`82cf7d5`) e foi avançada até `529f0f9`; erro no contrato sobre codificadores não reconhecidos, pego pelos testes antes do piloto e corrigido no contrato.
- Observação: os rótulos de `tools/analise_erros.py` falam em "consulta" (herdado da SQLI001); pendente ajustar.
- **Pendente: aprovação do orientador** do escopo ampliado.

## 2026-11-04 · Fases A e B integradas (agente em worktree isolada)
- Nove regras entregues: HASH001, WEAKRAND001, CRYPTO001, COOKIE001 (padrão) e CMDI001, PATH001, LDAPI001, XPATH001, TRUST001 (fluxo). Diário completo e tabelas em `docs/decisoes/fases_a_b.md`. Merge no orquestrador com conflitos resolvidos em `src/regras/__init__.py` (união das linhas de import) e `tests/test_interpretador.py` (filtro `["SQLI001"]`). **116 testes passando**.
- **Verificação independente:** reexecução das avaliações finais de WEAKRAND001, HASH001, CRYPTO001 e COOKIE001 deu amostra e contagens idênticas às registradas; controles SQLI001 (2/100) e XSS001 (0/100) inalterados após as mudanças do parser.
- Resultados: regras de padrão 72% a 100% de cobertura sem erro nos casos avaliados; regras de fluxo 0% (SQLI001 2%). Ressalvas em `limitacoes.md` e no README.
- **Ajustes de regra após o piloto (registrados pelo agente):** HASH001 (cobertura 30% na v1; passou a enxergar chamadas dentro de `if/catch` pelo parser, motivado pela métrica do piloto) e CMDI001 (0% na v1; critério de limitação restringido; amostra final de semente 2026, já vista, descartada e refeita com semente 2027). Resultados da v1 preservados em `resultados/2026-11-03_cmdi001_*_v1`. **Ressalva metodológica:** ajustar uma regra olhando a métrica do piloto reduz a independência do resultado; a amostra final só foi rodada depois.
- Problema de ambiente do agente: worktree nasceu de commit antigo e foi reposicionada em `529f0f9`.
- Pendentes: aprovação do orientador; decidir se o critério restrito é retroportado para a SQLI001; melhorias do motor listadas em `limitacoes.md`; revisão humana da IA.

## 2026-11-04 · Restante das fases: verificações, revisão da IA e erros

**Reexecução independente das 5 avaliações de fluxo (issue #23):** CMDI001, PATH001, LDAPI001, XPATH001 e TRUST001 foram reexecutadas com a mesma semente e exclusões: amostras e contagens **idênticas** às registradas (todas com 0 casos avaliados). Causa comum do 0% (de `analise_erros.md`): argumento do destino de origem indeterminada em todos os arquivos (ex.: `new File(fileName)` com valor vindo de método auxiliar; `getSession` em 60/60 no TRUST001). Isso reforça a hipótese do motor linear, mas **não foi alterado** (melhorias do motor: issue #20; qualquer ajuste exige amostra nova e disjunta).

**`tools/analise_erros.py` (issue #18):** rótulos genéricos ("origem do argumento indeterminado(a) em: ...") em vez de "consulta"; todos os `analise_erros.md` foram regenerados.

**`docs/relatorio_avaliacao.md`:** gerado por `tools/relatorio_avaliacao.py` a partir dos `metricas.json` (piloto e final de todas as regras, inclusive versões v1 descartadas).

**Instalação limpa revalidada (clone da `main` no GitHub, pasta curta, Python 3.14.0, sem `.env`):** pip ~1 min 22 s, scanner (62 arquivos, 26 achados), 116 testes, 11 regras, `--regras XXX` com saída 2, Streamlit sobe e `/_stcore/health` ok (encerrado com `taskkill` do próprio PID); interface não aberta em navegador; Benchmark não clonado. Problemas apontados (todos de documentação, em `docs/como_executar.md`: números e saídas de 03/11, URL do clone, KeyError antigo, subpastas de `exemplos_dev`): **corrigidos**.

**Revisão da IA (issue #15) — preparada, NÃO concluída:**
- `tools/revisao_ia.py` sorteou 20 casos (5 por regra de padrão com achado: HASH, WEAKRAND, CRYPTO, COOKIE; semente 42) de relatórios de avaliação final, diferentes do único caso usado para validar a IA (`exemplos_dev/01_concatenado`), e gerou `resultados/2026-11-04_revisao_ia/` (relatórios, interpretações, `planilha_revisao.csv` com colunas de avaliação **em branco** para o revisor humano). A classificação (fidelidade, correção técnica, informações inventadas, clareza) **precisa ser feita por uma pessoa**; não foi preenchida nem simulada.
- **Resultado das chamadas: 8 de 20 com explicação (40%); 12 falharam:** 9 × `429 RESOURCE_EXHAUSTED`, 2 × `503` e 1 × `ReadTimeout`. A mensagem do 429 diz **"generate_content_free_tier_requests, limit: 20 ... per day ... on Free Tier"** e cita o modelo `gemini-3.6-flash` (o `.env` aponta para `gemini-3.5-flash`; o motivo da diferença não foi apurado). Ou seja, **a chave usada ainda está na camada gratuita (20 requisições por dia)**, não numa conta com billing. A troca de conta feita pelo usuário resolveu o 403 anterior, mas não tirou a chave do free tier. A assinatura de consumidor (ex.: Google AI Pro) e o billing da API são, em geral, separados; confirmar no console do projeto.
- **Erro meu:** o interpretador repetia a chamada em caso de 429 (3 tentativas), o que **gastou cota à toa**. Corrigido: 429/`RESOURCE_EXHAUSTED` não é mais repetido (teste `test_cota_esgotada_nao_repete`). `tools/revisao_ia.py` agora é **retomável**: reaproveita interpretações já bem-sucedidas, para só refazer as 12 que falharam depois que a cota voltar (a mensagem indicou ~17 h) ou com billing.
- Verificação automática auxiliar na planilha (`verif_auto_*`: ID válido e linhas citadas pertencem ao achado) **não substitui** a revisão humana. Nas 2 explicações lidas de relance, as linhas citadas existiam no achado.

**Ainda não feito / dependente de pessoa:** revisão humana da IA; cronometrar a demonstração; aprovação do orientador; tag final de versão (adiada: M12 pede congelar após correções, revisão da IA e aprovação).

## 2026-11-12 · Modelo de IA final e retomada da revisão da IA
- **Decisão do autor:** o modelo final é **`gemini-3.5-flash`**. Motivos: único modelo validado com chamadas reais (piloto de 03/11 e revisão), enquanto o `gemini-3.8-flash` deu 503 em todas as tentativas. Fecha a decisão pendente do plano 1.1 e a issue #17.
- **Revisão da IA retomada** (`tools/revisao_ia.py`, mesma pasta `resultados/2026-11-04_revisao_ia/`, mesma semente e mesmos 20 casos): de 8 passou para **15 explicações** com status `ok`. Na 1ª execução, 7 falhas: 3 × `503`, 1 × `504 DEADLINE_EXCEEDED`, 3 × `429` de limite **por minuto** (`GenerateRequestsPerMinutePerProjectPerModel-FreeTier`, valor 5). Na 2ª execução, 5 falhas: 4 × `429` de limite **por dia** (`GenerateRequestsPerDayPerProjectPerModel-FreeTier`) e 1 × `429` por minuto. Faltam os casos 02, 09, 12, 18 e 19; rodar o mesmo comando em outro dia.
- A quota continua citando `gemini-3.6-flash`, embora a requisição use `gemini-3.5-flash` (o registro de cada interpretação grava `gemini-3.5-flash`). Hipótese não verificada: o nome é um alias do lado do Google. Não muda o resultado.
- A chave continua na camada gratuita (5 req/min, 20 req/dia).
- A planilha (`planilha_revisao.csv`) foi regenerada; as colunas de avaliação humana seguem **em branco**. Pelo plano 1.1 (ordem de corte, item 3), a revisão pode ser feita com 10 relatórios se faltar tempo; já há 15 explicações disponíveis.
- Documentação atualizada para o estado atual: README (título, estado, escopo, stack, visão futura, plano), `limitacoes.md` (cabeçalho com as 11 regras), `como_executar.md` (modelo final, erro 429), `demonstracao.md` (passo com regra de padrão e resultados consolidados), `Plano_de_Marcos_TCC1.1.md` (estado por marco).

## 2026-11-12 · Páginas de revisão da IA e de resultados na interface
- Pedido do usuário: facilitar a leitura dos relatórios e a revisão humana. Duas páginas Streamlit em `pages/` (multipágina nativo; `app.py` continua sendo o scanner e `tests/test_app.py` não mudou).
- **A avaliação humana vai para `avaliacao_humana.csv`, separado da `planilha_revisao.csv`**, porque `tools/revisao_ia.py` regenera a planilha do zero e apagaria o que foi preenchido. Valores já preenchidos na planilha são aproveitados; os da página têm prioridade.
- A lógica fica em `src/visualizacao.py` (sem Streamlit, testada); as páginas só apresentam. Nenhuma página executa o scanner sobre o Benchmark nem chama a IA.

## 2026-11-12 · Interface do scanner e CSV reformulados (pedido do usuário)
- **Seleção de regras:** o rádio Geral/Dedicada com lista de IDs virou dois quadros (fluxo e padrão) com caixas de seleção (nome, ID, CWE e descrição curta) e atalhos *Todas / Só fluxo / Só padrão / Nenhuma*. "Revisão geral" e "dedicada" continuam existindo e são deduzidas da seleção.
- **Resultado em abas:** Achados (cartões com trecho de código e a explicação da IA dentro do achado), Tabela, Limitações e JSON navegável (`st.json`).
- **CSV:** o antigo `relatorio.csv` não dizia a regra, o método, o motivo nem o porquê das limitações, e abria sem acentos no Excel. Agora: `achados.csv` (novo, um achado por linha, com regra, nome, CWE, método, linhas, fonte, destino, percurso, evidência e motivo) e `relatorio.csv` (um arquivo por linha, com regras executadas, resumo dos achados e motivos das limitações), ambos UTF-8 com BOM. Nenhuma ferramenta lia o CSV antigo (o avaliador usa o objeto do relatório), então a mudança não afeta métricas. Os CSVs já gravados em `resultados/` ficaram como estavam; `tools/piloto_benchmark.py` não mudou.

## 2026-11-12 · CSV como planilha de triagem e correção (pedido do usuário)
- Avaliação do usuário: o CSV "aparenta ser inútil", porque só repetia o relatório. Decisão: o JSON continua sendo o registro técnico; o CSV passa a ter **outro uso**, o de planilha de trabalho.
- `achados.csv` acrescenta o **código da linha**, o **caminho do dado** legível ("id recebe ... → ..."), **o que significa**, **como corrigir**, referência, categoria **OWASP Top 10 (2021)**, explicação da IA (quando pedida na interface) e colunas para acompanhar a correção (**Situação** = `a verificar`, Responsável, Observações).
- Os textos de significado e correção ficam em `src/regras/guia.py`: fixos por regra, escritos a partir dos OWASP Cheat Sheets e páginas CWE, **sem IA** e sem participar da detecção. A categoria OWASP segue a lista de CWEs de cada categoria do Top 10 2021 (89, 78, 90, 643, 79 → A03; 22 → A01; 327, 328, 330 → A02; 501 → A04; 614 → A05); conferir na fonte antes de citar no texto do TCC.
- `relatorio.csv` vira "cobertura por arquivo", com resultado em linguagem simples e o que não foi analisado.
- **Separador `;`** (antes `,`): o Excel em português usa `;` como separador de lista e abria o arquivo antigo numa única coluna. Quem ler por programa deve usar `delimiter=";"`.
- Não há gravidade/severidade: seria um julgamento sem base no projeto; a categoria OWASP e o CWE servem para agrupar.

## 2026-11-12 · Relatório completo em CSV (pedido do usuário)
- O usuário quer que o CSV baixado na interface tenha tantas informações quanto o JSON. O `relatorio.csv` passa a ser o **relatório completo em seções** (resumo da execução, arquivos, achados, limitações e explicação da IA), com todos os campos do JSON (inclusive hash, versões, entrada, avisos gerais, fonte, destino, evidência e todas as linhas). Um teste confere que cada campo do JSON aparece no CSV.
- O `achados.csv` continua como tabela única de triagem (sem seções), para filtrar no Excel ou ler por programa.
- Consequência: o `relatorio.csv` não é mais uma tabela única; para ler por programa, use o `relatorio.json` ou o `achados.csv`.

## 2026-11-12 · Destinos ignorados em silêncio pelo parser (return, throw, campo/array, lambda)
- **Relato do usuário:** num arquivo próprio com 7 vulnerabilidades de fluxo (`TaintFlowVulnerabilitySuite.java`), o scanner achou 3; SQLI001, CMDI001, LDAPI001 e XPATH001 não apareceram. Num segundo arquivo, o CMDI001 também faltou.
- **Causa (verificada):** `src/parser_java.py` descartava a instrução `return`. Nos 5 casos que faltaram, o destino estava em `return ...` (ex.: `return stmt.executeQuery(query)`). A configuração das regras (fontes e destinos) estava correta. **Agravante:** o arquivo saía `concluido` sem limitação, ou seja, uma falha silenciosa, contra o princípio "incerteza é declarada".
- **Sondagem de outras construções:** além do `return`, também passavam em silêncio `throw`, atribuição a campo (`this.rs = ...`), atribuição a posição de array e lambda/classe anônima.
- **Correção:** `return`, `throw` e atribuição a campo/array → a chamada é analisada como uma chamada comum; outra expressão com chamadas (ex.: ternário) → construção não analisada (`parcial`). Lambda e classe anônima → construção não analisada, com as chamadas visíveis (limitação, nunca silêncio). Testes em `tests/test_construcoes_ocultas.py`. Resultado nos arquivos do usuário: 7/7 e 5/5.
- **Efeito no Benchmark:** reexecutei o scanner corrigido sobre todas as amostras já medidas e comparei arquivo por arquivo com os relatórios gravados. Só a avaliação final da WEAKRAND001 mudou: BenchmarkTest02075, 02076 e 02160 (seguros pelo gabarito) passaram de `concluido` sem achado (TN) para `parcial` (limitação em `return generator.nextDouble()`). TN 44 → 41, cobertura 0,94 → 0,91; precisão e recall continuam 1,00. As diferenças em `hash001_piloto_v1` já existiam com o parser antigo (vêm da mudança da HASH001 de 03/11).
- **Metodologia:** a correção não foi motivada nem ajustada pelo Benchmark (veio dos arquivos do usuário), então a reexecução na **mesma** amostra final é uma nova medição legítima, não um ajuste. Registro: `resultados/2026-11-12_weakrand001_avaliacao_final_parser_v2/` (mesma semente e mesma amostra, conferido). O resultado de 03/11 foi preservado e marcado como substituído (`SUBSTITUIDAS` em `src/visualizacao.py`). **Ressalva honesta:** os 3 TN antigos eram "concluídos" sem que o scanner tivesse olhado o `return`; o número correto do comportamento atual é 91%.
- Pendente com o orientador: confirmar se essa reexecução na mesma amostra é aceita, ou se prefere uma amostra nova e disjunta.

## 2026-11-12 · Vários arquivos na interface (pedido do usuário)
- A interface aceita **vários `.java` ou um `.zip`** (e vários exemplos) numa execução só. A lógica fica em `src/entrada.py` (testável, sem Streamlit): grava os arquivos numa pasta temporária, chama o mesmo `analisar_pasta` da linha de comando e troca o caminho temporário pelo **nome original** no relatório. Antes, até com um arquivo, o relatório mostrava `C:/Users/.../Temp/tmpXXXX/arquivo.java`.
- Zip: só `.java`; caminhos com `..`, raiz ou letra de unidade são neutralizados (nada é gravado fora da pasta temporária); limite de 500 arquivos e 20 MB descompactados. Nomes repetidos ganham sufixo ` (2)`.
- Nenhuma mudança no scanner nem nas regras; as métricas não mudam.

## 2026-11-12 · `limitacoes.md` reescrito como documento único
- O arquivo crescia por blocos datados (SQLI001, XSS001, Fases A e B) e já dizia coisas desatualizadas. Foi reescrito por área, com uma seção própria para os limites da IA (pedido do usuário) e a distinção entre o que **gera aviso** (`parcial`) e o que **passa em silêncio**.
- Sondagem nova: destino fora da lista (ex.: `jdbcTemplate.query`) deixa o arquivo `concluido` sem achado, ou seja, falso negativo silencioso. Isso é inerente às listas fixas e foi apenas documentado, sem mudança no código.
- Registrado como limitação, não corrigido: o prompt da IA ainda fala em "scanner de SQL Injection" e sugere "consulta parametrizada". Mudá-lo agora invalidaria as 15 explicações da revisão; fica como decisão pendente.

## 2026-11-14 · Reunião com o orientador e plano pós-reunião (branch `feature/update1.1`)
- **Reunião em 14/11/2026, após a aula.** Preocupação do autor: a entrega não ser concluída com base no projeto atual. **O orientador confirmou que o projeto atual pode ser entregue** e que há tempo para continuar (fecha a issue #11: recorte, XSS antecipado e Fases A e B aprovados). Pediu para melhorar a apresentação do projeto e fazer pequenas melhorias: (1) alterar o prompt da IA para sugerir uma correção de código; (2) melhorar a análise e a apresentação dos dados do OWASP Benchmark; (3) outros detalhes.
- **Revisão humana dos artefatos:** o orientador perguntou sobre ela. Foi mostrado que já existe, mas só no Benchmark, e que será implementada também na análise geral. **Aprovado pelo orientador.**
- **Limite de requisições do Gemini (#25):** solução temporária informada ao orientador: o autor vai pesquisar como usar os créditos do Google Cloud.
- **Decisões do autor (16/11):** adicionar grau de **severidade** aos achados (revê a decisão de 12/11, "não há gravidade/severidade"), com severidade fixa por regra e fonte declarada; a decisão sobre o JDK para o ciclo corrigir → verificar fica para depois (a máquina só tem o JRE 8).
- **Plano em fases**, a partir de `PROMPT_MELHORIAS_TCC.md` (documento de instruções do autor; versionado em `docs/` em 16/11, commit `6874f47`), reordenado para pôr os pedidos da reunião à frente. Cada fase tem issue própria: #44 (0, teste de contrato do JSON), #45 (1, provedor de LLM), #46 (2, prompt com correção de código), #47 (3, schema, severidade, confiança e SARIF), #48 (4, revisão humana geral), #49 (5, Benchmark), #50 (6, corrigir → verificar; depende do JDK), #51 (7, triagem de falsos positivos) e #52 (8, fluxo entre classes; proposta: TCC 2).
- **Regra das fases:** evoluir o código atual, sem reescrever módulos; o JSON atual continua válido (campos novos são opcionais, nada é removido ou renomeado); a detecção continua sem IA.
- Stack confirmada: o scanner é em **Python** (tree-sitter), não em Java; os testes das fases são em **pytest** (o prompt de melhorias citava JUnit).
- Branch renomeada de `ArthurSouzaDev/Feature-Update-apos-reunião-com-orientador` para `feature/update1.1` (pedido do autor, por causa da reunião).
- **Ambiente:** 3 testes de interface (`test_app.py` ×2, `test_visualizacao.py::test_paginas_abrem_sem_erro`) falham nesta máquina, também na `main`, porque o Controle de Aplicativos do Windows bloqueia uma DLL do pandas (`_ujson`) usada pelo Streamlit. Não é regressão do código; linha de base: 143 passed, 3 failed.

## 2026-11-16 · Fase 1: provedor de LLM (issue #45)
- **Problema:** o Gemini era chamado direto por `cliente_gemini()`; trocar de provedor exigia editar código e não havia como **desligar** a IA por configuração (ponto de privacidade).
- **Feito (extensão, sem reescrita):** `src/llm.py` com o protocolo `LlmProvider` (`nome`, `modelo`, `gerar_json`), `GeminiProvider` (o código de `cliente_gemini`, movido para uma classe; **padrão**) e `DesligadoProvider` (`LLM_PROVIDER=nenhum`). O interpretador continua recebendo um cliente `prompt -> JSON`; `cliente_do_provedor()` cria esse cliente a partir do provedor configurado. `cliente_gemini()` foi mantido para `tools/revisao_ia.py`, que usa sempre o Gemini, para a revisão (#15) não misturar modelos.
- **Alternativas descartadas:** (a) LangChain ou biblioteca similar: dependência grande para uma chamada só, e esconderia o prompt e a resposta bruta que o projeto registra; (b) já implementar Claude e um modelo local: sem chave nem hardware para validar agora; só o espaço foi deixado (`PROVEDORES`); (c) schema genérico (JSON Schema padrão) para todos os provedores: adiado para a fase 3 (#47), porque o Gemini recusa `additionalProperties` e o `SCHEMA_GEMINI` atual já funciona.
- **Verificação:** `tests/test_llm.py` (9 testes, provedor falso, sem rede) e `tests/test_app.py::test_ia_desligada_esconde_o_botao`. Os testes de interface foram executados com o Python do sistema (o pandas do `.venv` é bloqueado pelo Controle de Aplicativos): 8 passed. **Chamada real:** 1 requisição com o `.env` do autor: aceita e autenticada, mas a resposta foi `402 RESOURCE_EXHAUSTED` ("prepayment credits are depleted"). A camada chega até a API; uma resposta com sucesso **não** pôde ser verificada (#25).
- **Observação:** o `.env` do autor aponta para `gemini-3.1-flash-live-preview`, diferente do modelo final documentado (`gemini-3.5-flash`). Não alterado; a confirmar com o autor.

## 2026-11-16 · Fase 2: prompt da IA sugere código corrigido (issue #46, pedido da reunião de 14/11)
- **Pedido do orientador:** alterar o prompt da IA para sugerir uma correção de código. O prompt original (v1) era de SQL Injection e devolvia só texto.
- **Feito:** prompt **v2** (`INSTRUCAO_V2` em `src/interpretador_ia.py`), padrão da interface. Para cada achado, envia os dados do achado, a orientação fixa de correção da regra (`guia.py`) e o **trecho do código** (5 linhas antes e depois, numerado). Pede explicação, correção resumida e `codigo_corrigido` com `linha_inicio`/`linha_fim`. Campos novos **opcionais** em `Explicacao` e `versao_prompt` em `Interpretacao` (padrão `v1`, de modo que as gravações antigas continuam corretas). `src/correcao.py` aplica a correção numa **cópia** e gera o diff; a interface mostra o diff no cartão do achado e o `achados.csv` ganha a coluna "Código corrigido pela IA (não verificado)". `tools/piloto_ia_v2.py` faz o piloto real numa única requisição.
- **Decisão: v1 preservado.** `tools/revisao_ia.py` passa `versao_prompt="v1"` explicitamente. Um teste compara o v1 com o prompt gravado nas interpretações reais da revisão (#15). Mudar o v1 invalidaria as 15 explicações já geradas.
- **Decisão: código como "trecho que substitui as linhas X a Y", não como diff.** Diffs gerados por LLM costumam vir com cabeçalhos e contagens de linha errados e não se aplicam; um intervalo de linhas é simples de validar (precisa estar dentro do trecho enviado) e de aplicar. O diff é gerado localmente, com `difflib`. Código fora do trecho, com intervalo invertido ou sem linhas é **descartado**, mas a explicação fica e o motivo vai para `rejeitadas`.
- **Decisão: trecho em vez do arquivo inteiro.** Menos código enviado para fora (privacidade) e prompt menor (cota e tempo). Custo: correções que dependem de código fora do trecho podem sair incompletas; o prompt manda explicar em texto quando for o caso.
- **Alternativas descartadas:** (a) pedir um diff unificado à IA (motivo acima); (b) mandar o arquivo inteiro (privacidade e tamanho); (c) uma chamada por achado (gasta cota; o v2 mantém uma chamada por relatório).
- **Foco defensivo:** o prompt proíbe exploits, payloads e exemplos de entrada maliciosa.
- **Verificação:** `tests/test_correcao_ia.py` (18 testes): v1 igual ao gravado; trecho numerado no v2; validação do intervalo; código vulnerável **e corrigido** para SQLI001 e HASH001 (a correção escrita à mão, aplicada numa cópia, deixa de gerar achado e o original não é tocado). `tests/test_app.py::test_codigo_corrigido_pela_ia_aparece_como_diff` (provedor falso). Piloto com IA simulada: o resumo separa uma correção que elimina o achado de uma que não elimina.
- **Não verificado:** resposta real do v2. A chave nova colocada pelo autor em 16/11 também recebeu `402 RESOURCE_EXHAUSTED: Your prepayment credits are depleted`, com `gemini-3.1-flash-live-preview` e com `gemini-3.5-flash` (3 requisições no total). O erro é do **projeto** da chave: ele está no modo de créditos pré-pagos, que estão zerados. A cota gratuita exigiria uma chave de projeto sem billing ativo, ou recarregar os créditos (#25).

## 2026-11-16 · Provedor `vertex`: Gemini pelo Google Cloud (créditos do GCP, #25)
- **Pedido do autor:** usar as credenciais do Google Cloud enquanto ele configura a conta (solução combinada com o orientador em 14/11). O autor enviou um **código de autorização OAuth** (`4/0A...`). Ele não foi gravado em nenhum arquivo: o código vale uma vez, por poucos minutos, e é trocado por credenciais pelo próprio `gcloud`; não é uma chave de API.
- **Feito:** `VertexProvider` em `src/llm.py` (`LLM_PROVIDER=vertex`): o mesmo SDK `google-genai` com `vertexai=True`, projeto em `GOOGLE_CLOUD_PROJECT` e região em `GOOGLE_CLOUD_LOCATION` (padrão `global`). A autenticação é por **Application Default Credentials** (`gcloud auth application-default login`), gravadas pelo Google fora do repositório. Nenhuma chave ou token no código nem no `.env`.
- **Alternativa descartada:** gravar o código ou um token no `.env`/código. Violaria a regra "não expor credenciais", e o código expira em minutos.
- **Verificação:** 2 testes novos em `tests/test_llm.py` (sem rede). **Chamada real não feita:** o `gcloud` não está instalado nesta máquina e não há credenciais ADC.

## 2026-11-16 · Bloqueio do pandas pelo Windows: causa e correção
- **Sintoma:** `DLL load failed while importing _ujson: Uma política de Controle de Aplicativo bloqueou este arquivo`. A interface não abria pelo `.venv`, e os testes de interface falhavam (também na `main`).
- **Causa (verificada no log CodeIntegrity/Operational, eventos 3033/3077):** o **Smart App Control** do Windows (`VerifiedAndReputablePolicyState = 1`, política `{0283ac0f-fff1-49ae-ada1-8a933130cad6}`) bloqueou `pandas\_libs\_ujson.cp314-win_amd64.pyd` do **pandas 3.1.1**, que "não atende ao nível de assinatura". O Smart App Control libera binários assinados ou com reputação conhecida na nuvem da Microsoft; um arquivo de versão recente pode ainda não ter essa reputação.
- **Teste:** o pandas 3.1.0, instalado numa pasta temporária e carregado pelo mesmo Python do `.venv`, carregou. O bloqueio é por arquivo, não por pasta.
- **Correção:** `pandas==3.1.0` no `.venv` e fixado no `requirements.txt` (antes era só dependência indireta do Streamlit, sem versão fixa). Resultado: `pytest` com o `.venv`: **243 passed**, sem falhas.
- **Alternativa descartada:** desligar o Smart App Control. Reduz a proteção da máquina inteira e, em algumas versões do Windows, não pode ser religado sem reinstalar o sistema. Além disso, a máquina está num domínio, e a configuração pode ser gerenciada pela TI.
- **Risco:** uma atualização futura de outra dependência com extensão nativa pode ser bloqueada do mesmo jeito; o diagnóstico está em `docs/como_executar.md`, seção 4.

## 2026-11-16 · 504 no prompt v2 (causa e correção) e piloto real da fase 2 (#46)
- **Relato do autor:** com o `gemini-3.5-flash` e a chave gratuita, a interface mostrou `504 DEADLINE_EXCEEDED`.
- **Investigação (5 requisições reais, 1 achado de SQLI salvo indicação):**

| Chamada | Prazo | Tempo | Resultado |
|---|---|---|---|
| v2 com schema (interface) | 30 s | — | 504 (relato do autor) |
| v2 com schema | 180 s | 179,9 s | 504: travou até o prazo |
| v1 com schema | 90 s | 20,3 s | ok |
| v2 **sem** schema | 100 s | < 100 s (tempo exato não registrado) | ok, com código corrigido |
| piloto: v2 sem schema, **6 achados** | 180 s | **83,7 s** | ok, 6 de 6 com código |

- **Causa:** duas. (1) O prazo de 30 s, que a API do Gemini também usa como prazo no servidor, é curto para o v2. (2) Com o schema estruturado que incluía `codigo_corrigido`, a geração travou até o prazo. Hipótese, **não verificada**: a decodificação restrita pelo schema entra em laço em textos longos com aspas e quebras de linha (código). Sem o schema, o mesmo prompt respondeu.
- **Correção:** o v2 não envia schema (só `response_mime_type=application/json`); a validação local (`RespostaIA`) continua garantindo o formato. O prazo passou a ser configurável em `LLM_TIMEOUT_S`, com padrão de 180 s. O 504 deixou de ser repetido automaticamente (como o 429), para não multiplicar a espera. O v1 continua com o schema de sempre (`cliente_gemini`).
- **Alternativa descartada:** manter o schema e reduzir o pedido (sem código), o que contrariaria o pedido do orientador.
- **Piloto real** (`resultados/2026-11-16_piloto_ia_v2/`): 6 achados (SQLI, CMDI, XSS, HASH, CRYPTO e COOKIE), 1 requisição, 83,7 s, nenhuma rejeição. Na cópia corrigida, o scanner deixou de sinalizar 5 de 6. O CMDI001 continuou sinalizado: a IA trocou `Runtime.exec(cmd)` por `ProcessBuilder("ping", "-c", "1", host)`, o que remove o shell, mas o `host` continua sem validação. O scanner manter o achado é coerente com a orientação da regra (lista de valores permitidos). Revisão humana e compilação: **não feitas** (fases #48 e #50).
- Fecha a issue #46.

## 2026-11-16 · Explicação da IA salva no JSON e no CSV; cache local (issue #55, pedido do autor)
- **Problema:** depois de pedir a explicação, um F5 apagava a explicação e o código corrigido, e vê-los de novo custava outra requisição (cota de 20/dia e 1 a 2 minutos por chamada no v2). A interpretação só existia em `st.session_state`; o JSON baixado não a incluía.
- **Feito:**
  1. Campo **opcional** `interpretacao_ia` em `RelatorioExecucao`, preenchido só na exportação (`relatorio.com_ia`). Os achados não mudam: a IA continua sem criar nem alterar achados. Relatórios antigos continuam válidos (teste de contrato). O prompt v1 exclui o campo, então o texto da revisão (#15) não muda.
  2. A interface baixa um único **"Relatório completo (JSON)"** com a explicação (saiu o botão "Explicação JSON" separado). Os CSVs já levavam a explicação.
  3. Nova origem **"Abrir relatório salvo"** (`entrada.abrir_relatorio_salvo`): reabre o JSON e mostra achados e explicação sem chamar a API.
  4. **Cache local** (`src/cache_ia.py`): resposta bruta guardada por SHA-256 de modelo + prompt, em `resultados/tmp/cache_ia/` (fora do Git; `LLM_CACHE_DIR` muda a pasta). O prompt v2 não tem data nem ID de execução, então o mesmo código gera o mesmo prompt. Só respostas no formato válido são guardadas.
- **Alternativas descartadas:** (a) guardar a explicação dentro de cada `Achado`: misturaria o que o scanner encontrou com o que a IA disse, contra o princípio "a IA não altera achados"; (b) só o cache, sem o JSON: o usuário pediu para poder salvar; (c) persistir a sessão do Streamlit em disco automaticamente: mais complexo e menos transparente que um arquivo que o usuário baixa.
- **Limitações:** o JSON não guarda o código-fonte (privacidade e tamanho), então o relatório reaberto não mostra trecho nem diff. O cache guarda trechos do código no disco local.
- **Verificação:** `tests/test_salvar_ia.py` (10 testes: o JSON vai e volta igual, os CSVs depois de reabrir, relatório antigo abre, o cache evita a segunda chamada, separa modelos e não guarda resposta inválida) e `tests/test_app.py` (F5 simulado com duas sessões: 1 chamada só; a origem nova abre). `pytest`: 257 passed.

## 2026-11-18 · 503 do Gemini: sobrecarga do Google, não do pedido
- **Relato do autor:** erro 503 na interface; trocar por um arquivo menor não resolveu.
- **Teste (7 requisições, pedido mínimo `{"ok": true}`, sem arquivo):** `gemini-3.5-flash` 504 após ~60 s (2 vezes); `gemini-flash-latest` 504; `gemini-3.8-flash` e `gemini-3.5-flash-lite` 503 "high demand"; `gemini-2.5-flash` 404 (não oferecido a usuários novos). A listagem de modelos funcionou, então a chave é válida. **Conclusão:** sobrecarga dos servidores do Google, independente do tamanho do pedido.
- **Feito:** em 503, o interpretador espera 10 s e 30 s e tenta de novo (`ESPERAS_SOBRECARGA_S`); 429 e 504 continuam sem nova tentativa. A interface traduz o erro técnico numa frase (`mensagem_para_pessoa`): sobrecarga, prazo ou cota.
- **Alternativa descartada:** trocar o modelo automaticamente em 503: mudaria o modelo registrado sem o autor decidir, e os outros modelos estavam igualmente sobrecarregados.
- **Verificação:** 3 testes novos em `tests/test_interpretador.py` (repete e acerta na 3ª; desiste depois das esperas; mensagens). `pytest`: 258 passed.

## 2026-11-18 · Gravação automática da correção da IA com o código-fonte
- **Problema:** a explicação e o código corrigido pela IA só ficavam guardados se a pessoa baixasse o JSON; o cache (`resultados/tmp/cache_ia/`) guarda só a resposta bruta, sem dizer a que código pertence. O JSON também não levava o código-fonte, então o diff não aparecia ao reabrir.
- **Feito (pedido do autor):** campo opcional `codigos_fonte` em `RelatorioExecucao` (só na exportação; fora do prompt v1, que continua idêntico). `salvar_execucao` grava `resultados/execucoes/<execucao_id>/` (JSON + CSVs) sempre que a IA responde sem falha; "Abrir relatório salvo" lista essas execuções e reabre com o trecho e o diff. O JSON baixado também passa a levar o código.
- **Privacidade:** a pasta contém o código analisado e está no `.gitignore`.
- **Verificação:** suíte completa, 259 passed (testes novos em `test_salvar_ia.py` e `test_app.py`).

## 2026-11-18 · Leitor de achados
- **Pedido do autor:** ler o `achados.csv` dentro da interface. Página `pages/3_Leitor_de_achados.py` e módulo `src/leitor_achados.py`.
- **Escolhas:** só as colunas de acompanhamento (Situação, Responsável, Observações) são editáveis, para a planilha não divergir do relatório técnico; a gravação vai para o `achados.csv` da execução, e o `relatorio.json` não é alterado. Lê UTF-8 com BOM e também Windows-1252, com `;` ou `,` (CSV salvo pelo Excel). Valores de Situação sugeridos: a verificar, confirmado, falso positivo, corrigido, risco aceito.
- **Verificação:** `tests/test_leitor_achados.py` (8 testes, incluindo a página com `AppTest`); suíte completa 267 passed.

## 2026-11-19 · Modelo principal e modelo reserva
- **Pedido do autor:** usar a mesma configuração de outro projeto: principal `gemini-3.5-flash-lite`, secundário `gemini-3.1-flash-lite`. Antes havia um modelo só (`gemini-3.5-flash`), que repetia no 503 e desistia em 429/504.
- **Feito:** variável opcional `GEMINI_MODEL_RESERVA`; `cliente_reserva()` cria o mesmo provedor com o outro modelo. `interpretar(..., reserva=)` manda o prompt para a reserva quando o principal falha por qualquer motivo; com reserva, o principal não espera em 503. O campo opcional `Interpretacao.falha_modelo_principal` registra o erro do principal, e `modelo` passa a ser o que respondeu (aparece na interface, no JSON e no CSV). Cada modelo tem o seu cache, para uma resposta da reserva nunca ser atribuída ao principal.
- **Fora do escopo:** `tools/revisao_ia.py` (revisão #15) continua com um modelo só, para não misturar modelos na avaliação; `tools/piloto_ia_v2.py` também não usa reserva.
- **Verificação:** `tests/test_modelo_reserva.py` (7 testes, modelos simulados); suíte completa 275 passed. **Não testado com a API real.**

## 2026-11-19 · Relatórios orientados a "o que corrigir"
- **Problema (relato do autor):** depois de rodar o scanner e a IA, era difícil achar nos relatórios o que corrigir. A IA já estava nos dois, mas no CSV ficava entre a 19ª e a 21ª de 24 colunas e, no JSON, só na linha ~400, separada dos achados (ligada por ID) e misturada ao prompt e à resposta bruta.
- **Feito:** (1) seção `plano_de_correcao` no topo do JSON exportado (modelo `ItemCorrecao`, campo opcional; fora do prompt v1 e descartada ao reabrir, pois é derivada); sem IA, usa a orientação fixa da regra. Só nas exportações da interface (com IA ou código): a linha de comando e o Benchmark continuam iguais. (2) `COLUNAS_ACHADOS` reordenado: correção logo depois do código, detalhes técnicos no fim; nomes iguais, então planilhas antigas continuam abrindo no Leitor de achados. (3) `salvar_execucao` passa a manter a triagem (Situação, Responsável, Observações) ao regravar uma execução.
- A execução real de 19/11 (`20261119T132615`, 11 achados, IA pela reserva `gemini-3.1-flash-lite` após 503 no principal) foi regravada no formato novo, sem nova requisição.
- **Verificação:** suíte completa, 281 passed.

## 2026-11-19 · Prompt v3: correções compiláveis (auditoria das sugestões da IA)
- **Origem:** auditoria do autor (`prompt-correcao-vulnerabilidades.md`, fora do repositório) sobre a execução `20261119T132615`. Problemas nas sugestões do v2: classe inexistente (`MapVariableResolver`), biblioteca fora do `pom.xml` (`org.owasp.encoder`), `NullPointerException` em valores de `getParameter`, desvio por prefixo no PATH, escape LDAP fora da RFC 4515 e GCM sem IV.
- **Feito:** prompt **v3** (padrão; o v2 fica intacto para reproduzir resultados antigos) com regras de compilação (Java 17, só API padrão, classe auxiliar só como classe anônima ou lambda), `imports`, null-safety, validação que falha fechada e sem chamadas repetidas com efeito colateral; `diretriz_ia` por regra nas 6 regras auditadas, enviada como `diretriz_de_correcao`; orientação fixa (`como_corrigir`) dessas regras corrigida. Campo `Explicacao.imports` (normalizado; inválidos descartados e registrados) e `Interpretacao.avisos` (dependência fora da plataforma Java, sem descartar a resposta). Imports entram no diff (`correcao.com_imports`), no CSV e no `plano_de_correcao`.
- **Correções de referência:** os 6 blocos pedidos estão em `docs/correcoes_referencia.md` e são verificados por `tests/test_correcoes_referencia.py` (sintaxe pelo parser, scanner e requisitos). **Sem `javac`** (JRE 8; #50). PATH001 e CMDI001 continuam sinalizados pelo scanner depois de corrigidos: a defesa é validação por `if`, que o motor linear não reconhece (#20); registrado como esperado no teste.
- **Piloto real:** 1 requisição, reserva `gemini-3.1-flash-lite` (principal com 503): os 6 casos cumpriram os requisitos e passaram no parser. Revisão manual achou `cipher.doFinal` chamado duas vezes no CRYPTO001 (IllegalStateException no GCM); instrução e diretriz reforçadas. A requisição de confirmação recebeu 503 nos dois modelos: pendente.
- **Verificação:** suíte completa, 317 passed.
