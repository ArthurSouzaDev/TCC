# Limitações do projeto

Estado em 12/11/2026. Este documento reúne **tudo o que o projeto não faz ou faz com restrições**: o scanner, cada regra, a IA, a avaliação no OWASP Benchmark e a interface. O histórico de como cada limitação foi encontrada fica em [`decisoes.md`](decisoes.md); os números completos, em [`relatorio_avaliacao.md`](relatorio_avaliacao.md).

> **Regra de leitura mais importante:** ausência de achado **não** significa código seguro. Um arquivo `parcial` não foi analisado por inteiro, e algumas situações (seção 2.3) passam sem nenhum aviso.

## Sumário

1. [Resumo em uma página](#1-resumo-em-uma-página)
2. [Scanner (motor de análise)](#2-scanner-motor-de-análise)
3. [Limitações por regra](#3-limitações-por-regra)
4. [IA (interpretação dos achados)](#4-ia-interpretação-dos-achados)
5. [Avaliação no OWASP Benchmark](#5-avaliação-no-owasp-benchmark)
6. [Interface](#6-interface)

---

## 1. Resumo em uma página

| Área | Limitação principal | Consequência |
|---|---|---|
| Scanner | Fluxo **linear dentro de um método**: `if`, laços, `switch`, ternário e métodos auxiliares não são percorridos | Regras de fluxo analisam só 0% a 2% dos casos do Benchmark |
| Scanner | Fontes e destinos por **lista fixa de nomes**, sem análise de tipos | API fora da lista (ex.: `JdbcTemplate`) passa **sem aviso**; método homônimo pode gerar falso positivo |
| Regras | XSS001 não distingue contexto de saída; WEAKRAND001 sinaliza qualquer `Random`; TRUST001 não reconhece sessão vinda de parâmetro | Falsos positivos e negativos assumidos, documentados nos contratos |
| IA | Chave na **camada gratuita**: 5 requisições por minuto e 20 por dia | Explicações falham com erro 429 quando a cota acaba |
| IA | Código corrigido sugerido (prompt v2) **não é compilado nem verificado**; só os IDs e o intervalo de linhas são validados automaticamente | Qualidade das explicações e correções depende da **revisão humana, ainda não feita** |
| IA | O relatório e trechos do código são enviados a um serviço externo | Não usar com código confidencial; `LLM_PROVIDER=nenhum` desliga a IA |
| Avaliação | Benchmark sintético, amostras de 20 a 100 casos por regra, métricas só sobre os casos concluídos | Precisão e recall de 1,00 **não** indicam qualidade geral |
| Interface | Uso local, um usuário, resultado só na memória da sessão | Fechar a aba perde o resultado (exporte antes) |

---

## 2. Scanner (motor de análise)

### 2.1 O que é analisado

- Linguagem: **somente Java** (`.java`). JSP, XML de configuração, Kotlin e bytecode não são lidos.
- Unidade de análise: **um método por vez**, de cima para baixo, sem desvios.
- Construções suportadas: declaração e atribuição de variáveis locais, cópia, concatenação com `+` e `+=`, chamadas de método, `new X(...)`, `try` sem recursos (só o corpo), parênteses e casts.
- Desde 12/11/2026, também: chamadas dentro de `return`, `throw` e de atribuição a campo ou posição de array (`this.x = ...`, `a[0] = ...`). O valor guardado em campo/array não é acompanhado depois.
- O código **nunca é executado**.

### 2.2 O que vira `parcial` (o scanner avisa)

Nestes casos o arquivo sai `parcial`, com uma limitação que diz a linha e o motivo. Nenhum deles é tratado como seguro.

| Situação | Exemplo | Motivo registrado |
|---|---|---|
| Desvios e laços | `if`, `for`, `while`, `do`, `switch`, `try-with-resources`, `synchronized` | "construção 'if' não analisada" |
| Lambda e classe anônima | `() -> stmt.executeQuery(q)` | "construção 'lambda' não analisada" |
| Valor de origem desconhecida chegando a um destino | parâmetro do método (inclusive `@RequestParam` do Spring), campo da classe, retorno de método auxiliar, ternário, `String.format`, `StringBuilder`, coleções, `new` | "origem da consulta em ... não pôde ser determinada" |
| `catch` e `finally` | variáveis escritas lá dentro | viram desconhecidas |
| Erro de sintaxe ou construção não suportada | arquivo incompleto, interface sem métodos | estado `erro_parsing` ou `nao_suportado` |

As regras de fluxo novas (CMDI001, PATH001, LDAPI001, XPATH001, TRUST001) usam um critério **restrito**: uma construção não analisada só vira limitação se esconder um destino daquela regra. SQLI001 e XSS001 usam o critério **amplo**: qualquer construção não analisada torna o arquivo parcial. Por isso os números das duas famílias não são diretamente comparáveis (issue #21).

### 2.3 O que passa sem aviso (falso negativo silencioso)

Nestes casos o arquivo pode sair `concluido` sem achado, mesmo havendo um problema real. São os pontos mais perigosos.

| Situação | Exemplo | Por quê |
|---|---|---|
| Destino fora da lista | `jdbcTemplate.query(...)`, `entityManager.createQuery(...)`, `createNativeQuery(...)`, frameworks em geral | Destinos são reconhecidos por nome; um nome desconhecido é uma chamada comum |
| Fonte fora da lista | entrada que não vem de `getParameter`, `getParameterValues`, `getHeader`, `getCookies` ou `getQueryString` (XSS001 tem lista maior) | Fontes por lista fixa |
| Fluxo entre métodos ou arquivos | valor externo lido num método e usado em outro | Análise só dentro de um método |
| Sessão HTTP vinda de parâmetro ou campo (TRUST001) | `void salvar(HttpSession s, ...)` | Sem tipos, não dá para saber que é uma sessão |

**Corrigido em 12/11/2026:** antes dessa data, `return`, `throw`, atribuição a campo/array e lambda também passavam em silêncio (ex.: `return stmt.executeQuery(sql)` não gerava achado). Ver `decisoes.md` e a issue #34.

### 2.4 Falsos positivos possíveis

- **Sem análise de tipos:** um método chamado `execute`, `exec` ou `search` numa classe que não é JDBC, `Runtime` ou LDAP também é tratado como destino.
- **Sem sanitização modelada** (exceto XSS001): validar a entrada antes de usá-la (lista de valores permitidos, `Integer.parseInt`...) não é reconhecido como proteção. O valor passa a desconhecido, o que gera limitação e não achado, mas o scanner também nunca conclui que ficou seguro.

### 2.5 O que o motor precisaria para cobrir mais

Junção de ramos (`if/else`, `switch`, ternário), propagação por coleções (`list.add`), constantes estáticas qualificadas e análise entre métodos (issue #20). Sem isso, as regras de fluxo continuam perto de 0% no Benchmark.

---

## 3. Limitações por regra

Cobertura = fração dos casos da amostra final do Benchmark com análise concluída. Contrato de cada regra em `contrato_<ID>.md`.

| Regra | Tipo | Cobertura no Benchmark | Limitações específicas |
|---|---|---|---|
| SQLI001 (CWE 89) | fluxo | 2% (2/100) | Não reconhece `JdbcTemplate`, JPA/Hibernate nem outros frameworks; `prepareStatement` só é destino pelo 1º argumento. Nenhum dos 50 casos vulneráveis da amostra foi detectado (todos parciais). |
| XSS001 (CWE 79) | fluxo | 0% (0/100) | Só saída HTML genérica: **não distingue contexto** (atributo, JavaScript, URL, CSS); um valor escapado para HTML é tratado como seguro mesmo onde isso não basta. Sanitizadores por lista fixa. Detalhes: `decisoes/xss.md`. |
| CMDI001 (CWE 78) | fluxo | 0% (0/100) | Regra ajustada após o piloto; amostra final refeita com semente nova. |
| PATH001 (CWE 22) | fluxo | 0% (0/100) | Sinaliza `new File(x)` mesmo quando usado só para `getName()` (falso positivo). |
| LDAPI001 (CWE 90) | fluxo | 0% (0/40) | Amostra pequena (o Benchmark tem 59 casos). |
| XPATH001 (CWE 643) | fluxo | 0% (0/20) | Sinaliza `Pattern.compile(entrada)` (falso positivo); amostra pequena (35 casos no Benchmark). |
| TRUST001 (CWE 501) | fluxo | 0% (0/60) | Sessão vinda de parâmetro ou campo não é reconhecida (falso negativo silencioso); `request.setAttribute` e `ServletContext` não são cobertos. |
| HASH001 (CWE 328) | padrão | 72% | Algoritmo não literal (variável, propriedade) vira limitação. Regra ajustada após o piloto. |
| WEAKRAND001 (CWE 330) | padrão | 91% | Sinaliza **qualquer** `java.util.Random`, sem saber se o valor é usado para segurança (falso positivo em usos inofensivos). |
| CRYPTO001 (CWE 327) | padrão | 75% | Algoritmo/modo não literal vira limitação. |
| COOKIE001 (CWE 614) | padrão (ausência) | 100% (40/40) | `setSecure` dentro de `if`, cookie passado a outro método ou `setSecure` depois de `addCookie` viram limitação. Não cobre `Set-Cookie` via `setHeader`, nem `Secure` imposto pelo `web.xml` ou pelo servidor (possível falso positivo). Só 40 dos 67 casos medidos. |

---

## 4. IA (interpretação dos achados)

A IA **só explica** achados que o scanner já encontrou. Ela não detecta, não cria, não remove e não altera achados, e o relatório técnico continua válido mesmo quando ela falha.

### 4.1 Limites de uso da API (cota)

| Item | Valor atual | Observação |
|---|---|---|
| Modelo | `gemini-3.5-flash` | Modelo final (12/11/2026). O `gemini-3.8-flash` respondeu 503 em todas as tentativas. |
| Plano da chave | **Camada gratuita (Free Tier)** | Confirmado pelas mensagens de erro da API (issue #25). |
| Limite por minuto | **5 requisições** | Erro `429` com `GenerateRequestsPerMinutePerProjectPerModel-FreeTier`. Esperar o tempo indicado em `retryDelay` (cerca de 40 s). |
| Limite por dia | **20 requisições** | Erro `429` com `GenerateRequestsPerDayPerProjectPerModel-FreeTier`. Só volta no dia seguinte. |
| Tempo máximo por chamada | 180 s (`LLM_TIMEOUT_S`; era 30 s até 16/11/2026) | Acima disso, `ReadTimeout` ou `504 DEADLINE_EXCEEDED`. Com 30 s, o prompt v2 estourava sempre. |
| Servidor sobrecarregado | `503 UNAVAILABLE` (às vezes `504`) | Transitório e fora do controle do projeto; ocorreu em 03, 12 e 18/11 (em 18/11, até com um pedido mínimo, em 4 modelos). Desde 18/11 há 2 novas tentativas, com 10 s e 30 s de espera. |

- Cada clique em **"Pedir explicação à IA"** gasta 1 requisição (ou mais, se houver nova tentativa). A revisão completa (`tools/revisao_ia.py`) precisa de 20, ou seja, a cota de um dia inteiro.
- Novas tentativas: a interface tenta 2 vezes, com 1 s de espera; o `tools/revisao_ia.py` tenta 3 vezes, com 5 s. **Em 429 e 504 não há nova tentativa**, para não gastar cota à toa; em 503 há até 2 a mais, com 10 s e 30 s de espera.
- A mensagem de cota cita o modelo `gemini-3.6-flash`, embora a requisição use `gemini-3.5-flash`. O motivo não foi apurado (provável nome interno do Google); não muda o resultado.
- Para ter mais volume, é preciso ativar o faturamento (billing) no projeto da chave, no Google Cloud. Uma assinatura de consumidor (ex.: Google AI Pro) não é a mesma coisa.
- **Não rode `tools/revisao_ia.py` no dia de uma apresentação:** ele pode consumir a cota do dia.

### 4.2 Tamanho do relatório

- O relatório inteiro vai **numa única chamada**. Com muitos arquivos ou achados (ex.: um `.zip` grande), o prompt cresce, a resposta demora mais e aumenta a chance de estourar o prazo (`LLM_TIMEOUT_S`) ou de a IA deixar achados sem explicação (status `parcial`, com "sem explicação para: F-00xx").
- Não há divisão automática do relatório em partes, e o limite prático não foi medido. Para projetos grandes, filtre as regras (revisão dedicada) ou analise menos arquivos por vez antes de pedir a explicação.

### 4.3 O que a IA recebe e o que não recebe

- **Prompt v2 (padrão desde 16/11/2026):** recebe cada achado (arquivo, método, linhas, fonte, destino, percurso, motivo, regra, CWE, categoria OWASP e a orientação fixa de correção de `guia.py`) e o **trecho do código** de 5 linhas antes a 5 linhas depois do achado, numerado. **Não recebe o arquivo inteiro**: uma correção que dependa de código fora do trecho (outra classe, configuração, imports) pode sair incompleta.
- **Prompt v1** (usado só por `tools/revisao_ia.py`): recebe só o relatório técnico, sem código.
- Arquivos sem achado não são explicados, e um arquivo `parcial` não ganha explicação sobre o que deixou de ser analisado.

### 4.4 Versões do prompt e código corrigido

Desde 16/11/2026 (issue #46, pedido do orientador na reunião de 14/11), há duas versões de prompt, gravadas em cada interpretação (`versao_prompt`):

| Versão | Onde é usada | O que pede |
|---|---|---|
| v1 | `tools/revisao_ia.py` (revisão humana, #15) | Explicação e correção em texto. Escrito para SQL Injection; **mantido sem mudança**, porque as 15 explicações da revisão foram geradas com ele (um teste compara com o prompt gravado). |
| v2 | interface e `tools/piloto_ia_v2.py` | Vale para as 11 regras: explicação, correção resumida e **código corrigido**, com as linhas que ele substitui. |

Limitações do código corrigido:
- **Não é verificado:** não é compilado nem analisado de novo pelo scanner na interface. Pode não compilar, mudar o comportamento ou corrigir só em parte. A verificação é a fase "corrigir → verificar" (#50). `tools/piloto_ia_v2.py` roda o scanner na cópia corrigida, o que é **indicativo**: o scanner não sinalizar mais não prova que a correção está certa.
- **Validação automática só do intervalo:** um código cujo intervalo (`linha_inicio`/`linha_fim`) está fora do trecho enviado, invertido ou ausente é descartado (a explicação fica, e o motivo vai para `rejeitadas`). O conteúdo do código não é validado.
- **Piloto real (16/11/2026, `resultados/2026-11-16_piloto_ia_v2/`):** 6 achados (SQLI, CMDI, XSS, HASH, CRYPTO e COOKIE) numa requisição ao `gemini-3.5-flash`, em **83,7 s**. Os 6 vieram com código corrigido dentro do trecho, sem rejeição. Na cópia corrigida, o scanner deixou de sinalizar 5; o CMDI001 continuou sinalizado, porque a IA trocou `Runtime.exec` por `ProcessBuilder` com argumentos separados, mas sem validar o `host` (a orientação da regra pede lista permitida). É uma amostra pequena, de exemplos próprios e simples, **sem revisão humana nem compilação**: não mede a qualidade em código real.
- **Tempo:** o v2 é bem mais lento que o v1 (1 achado: v1 em 20 s; 6 achados: v2 em 84 s). O prazo de cada chamada é `LLM_TIMEOUT_S` (padrão 180 s); com muitos achados, ele pode não bastar.
- **Sem schema na API:** o v2 só pede JSON, sem schema estruturado, porque com o schema o modelo travou até o prazo (504). O formato é conferido localmente; uma resposta fora do formato vira status `falha`.
- A planilha de triagem continua trazendo a correção fixa e confiável por regra (coluna "Como corrigir", de `src/regras/guia.py`), independente da IA.

### 4.5 O que é verificado automaticamente e o que não é

| Verificação | Automática? |
|---|---|
| A resposta está no formato JSON esperado | Sim (senão, status `falha`) |
| A IA citou um ID de achado que não existe ou repetiu um ID | Sim: a explicação é **rejeitada** |
| Algum achado ficou sem explicação | Sim: status `parcial` |
| As linhas citadas no texto existem no achado | Só na revisão (`tools/revisao_ia.py`, coluna `verif_auto_*`) |
| O código corrigido (v2) substitui linhas dentro do trecho enviado | Sim: senão o código é **descartado** e a explicação fica |
| O código corrigido compila e elimina a vulnerabilidade | **Não** (fase #50); `tools/piloto_ia_v2.py` só reanalisa com o scanner, sem compilar |
| O conteúdo está tecnicamente correto, sem informação inventada e claro | **Não.** Só por revisão humana, que **ainda não foi feita** (0 de 15 explicações avaliadas; página "Benchmark - Revisão da IA", issue #15) |

### 4.6 Outras limitações da IA

- **Respostas variam:** o mesmo relatório pode gerar explicações diferentes a cada chamada. Prompt, resposta bruta, modelo e tempo ficam registrados em cada interpretação gravada.
- **Privacidade:** o relatório, com nomes de arquivos, nomes de métodos e trechos de código, é enviado ao Google. Pelos termos da Gemini API, o conteúdo enviado em serviços não pagos pode ser usado pelo Google para melhorar produtos (conferir os termos vigentes). **Não use a explicação por IA com código confidencial.** O scanner e os relatórios funcionam sem IA e sem internet. Desde 16/11/2026 (issue #45), `LLM_PROVIDER=nenhum` no `.env` desliga a IA por configuração: a interface não oferece a explicação e nada é enviado. O provedor desligado é testado (`tests/test_llm.py`, `tests/test_app.py`).
- **Um provedor só:** a camada `src/llm.py` permite outros provedores (Claude, modelo local), mas só o Gemini está implementado. Um modelo local resolveria a privacidade e a cota, ao custo de qualidade e de hardware; não foi avaliado.
- **Créditos (16/11/2026):** a chamada de verificação da fase 1 recebeu `402 RESOURCE_EXHAUSTED` ("prepayment credits are depleted"). A requisição foi aceita e autenticada, mas não há crédito no projeto da chave (#25; o autor vai usar os créditos do Google Cloud, como combinado com o orientador).
- **Avaliação da IA restrita:** a revisão usa só achados das 4 regras de padrão, porque as regras de fluxo não tiveram achados no Benchmark. A qualidade das explicações para regras de fluxo não será medida nesta amostra.

---

## 5. Avaliação no OWASP Benchmark

- **Benchmark sintético:** os casos são gerados por modelos e seguem padrões repetitivos (muitos `if`, métodos auxiliares, ternários). Bons ou maus resultados ali não se transferem automaticamente para código real.
- **Commit fixado** (`1fa16b8`) e **amostras** de 20 a 100 casos por regra (piloto e avaliação final disjuntos, semente fixa). LDAPI001, XPATH001 e COOKIE001 têm amostras menores porque o Benchmark tem poucos casos dessas categorias.
- **Métricas só sobre os casos concluídos:** precisão, recall e F1 ignoram os casos `parcial`. Precisão e recall de 1,00 nas regras de padrão valem para 72% a 100% dos casos, não para todos. Nas regras de fluxo quase nenhum caso foi concluído, então as métricas ficam indefinidas.
- **Ajustes após o piloto:** HASH001 e CMDI001 foram alteradas depois de ver o resultado do piloto (não da avaliação final), o que reduz a independência dessas duas medições (issue #22).
- **Reexecução da WEAKRAND001 na mesma amostra:** após a correção do parser de 12/11, a avaliação final foi refeita na mesma amostra (94% → 91%), porque a correção não veio do Benchmark. O orientador ainda precisa confirmar que aceita isso (issue #11).
- **Critérios de limitação diferentes** entre SQLI001/XSS001 (amplo) e as demais regras de fluxo (restrito): números não comparáveis diretamente (issue #21).
- **Independência:** as regras foram escritas a partir de documentação OWASP, CWE e Java, sem ler o código do Benchmark. As correções de 12/11 vieram de arquivos de teste do autor, não do Benchmark. Já a afirmação dos agentes que implementaram as Fases A, B e C, de que não leram os arquivos do Benchmark, não pode ser verificada.
- **Detalhamento dos erros:** cada pasta de avaliação em `resultados/` tem um `analise_erros.md` com a contagem das construções que tornaram os casos parciais (ex.: na SQLI001, `if` em 79 dos 100 casos, `while` em 14, `switch` em 13). Também dá para ler pela página "Benchmark - Resultados".

---

## 6. Interface

- **Uso local e individual:** o Streamlit roda na máquina de quem o abre, sem login nem controle de acesso. Não é feito para ser publicado na internet.
- **Resultado na memória da sessão:** ao fechar ou recarregar a aba, o resultado sai da tela. Desde 16/11/2026 (#55), o JSON baixado leva a explicação da IA e pode ser reaberto ("Abrir relatório salvo"), e a resposta da IA fica num cache local, reaproveitado quando o mesmo código é analisado de novo. O JSON reaberto não tem o código-fonte (sem trecho nem diff).
- **Cache da IA no disco:** `resultados/tmp/cache_ia/` guarda as respostas da IA, que podem conter trechos do código analisado. Fica fora do Git, mas no disco da máquina; apague a pasta se o código for confidencial.
- **Entrada:** só arquivos `.java` ou um `.zip` (do zip, só os `.java`; limite de 500 arquivos e 20 MB descompactados). O Streamlit limita cada envio a 200 MB por padrão. Arquivos são lidos como UTF-8, e caracteres inválidos são substituídos.
- **Revisão da IA:** as avaliações são gravadas em `resultados/2026-11-04_revisao_ia/avaliacao_humana.csv`, sem controle de edição simultânea: dois revisores ao mesmo tempo podem sobrescrever um ao outro. Não edite a `planilha_revisao.csv` no Excel; ao salvar, ele mudou o formato do arquivo (cada linha virou uma célula).
- **Páginas do Benchmark:** a página de revisão só mostra o código se o Benchmark estiver em `dados/benchmark/BenchmarkJava` (ver `como_executar.md`, seção 7.1). A página de resultados só lê resultados já gravados; não executa nada.
- **CSV:** usa `;` como separador (pensado para o Excel em português). Em Excel configurado em inglês, use Dados → De Texto/CSV. O `relatorio.csv` é dividido em seções e não é uma tabela única; para ler por programa, use o `relatorio.json` ou o `achados.csv`.
