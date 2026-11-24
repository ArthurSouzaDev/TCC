# Pendências do projeto

**Data:** 18/11/2026 · **Entrega prevista:** 15/12/2026 (27 dias) · **Branch de trabalho:** `feature/update1.1`

Lista única do que falta fazer, decidir ou verificar, com a issue de cada item. Atualize a data e marque `[x]` ao concluir; o histórico de cada decisão fica em [`decisoes.md`](decisoes.md) e as limitações aceitas em [`limitacoes.md`](limitacoes.md).

**Responsável:** **A** = autor · **O** = orientador · **D** = desenvolvimento (pode ser feito com o agente).

## Sumário

1. [Prioridade para a entrega](#1-prioridade-para-a-entrega)
2. [Motor de análise (fluxo de dados)](#2-motor-de-análise-fluxo-de-dados)
3. [Java/JDK para compilar as correções](#3-javajdk-para-compilar-as-correções)
4. [IA (Gemini)](#4-ia-gemini)
5. [Fases do plano pós-reunião](#5-fases-do-plano-pós-reunião)
6. [Avaliação no OWASP Benchmark](#6-avaliação-no-owasp-benchmark)
7. [Interface e ambiente](#7-interface-e-ambiente)
8. [Texto do TCC e apresentação](#8-texto-do-tcc-e-apresentação)
9. [Concluído em 16/11/2026](#9-concluído-em-16112026)
10. [Concluído em 18/11/2026](#10-concluído-em-18112026)

---

## 1. Prioridade para a entrega

Itens que o orientador pediu na reunião de 14/11 ou que bloqueiam outros:

| # | Pendência | Issue | Resp. | Situação |
|---|---|---|---|---|
| 1 | Testar "Abrir relatório salvo" no navegador (PR #56 mergeada em 18/11) | #55 | A | Falta o teste do autor no navegador |
| 2 | Revisão humana dos artefatos na análise geral (aprovada pelo orientador) | #48 | D | Não iniciado |
| 3 | Melhorar a análise e a apresentação dos dados do Benchmark (pedido do orientador) | #49 | D | Não iniciado; Benchmark clonado em 18/11 |
| 4 | "Melhorar a apresentação do projeto" e "outros detalhes" (pedido do orientador, sem detalhe) | #11 | A, O | Definir com o orientador o que entra |
| 5 | Decidir o JDK para o ciclo corrigir → verificar | #50 | A | Decisão adiada pelo autor |
| 6 | Cota da IA estável para a demonstração | #25 | A | Chave gratuita funcionando; créditos do Google Cloud em pesquisa |

---

## 2. Motor de análise (fluxo de dados)

O motor (`src/fluxo.py`) segue o dado **em linha reta, dentro de um método só**. É a causa principal da cobertura de 0% a 2% das regras de fluxo no Benchmark.

- [ ] **Junção de ramos** (`if/else`, `switch`, ternário): hoje qualquer desvio torna o arquivo `parcial`. Em 79 dos 100 casos da SQLI001, o `if` foi a construção que impediu a análise. Issue **#20**.
- [ ] **Laços** (`for`, `while`, `do`): mesmo efeito (`while` em 14 casos e `for` em 9 na SQLI001). Issue **#20**.
- [ ] **Coleções** (`list.add`, `map.put`, arrays): o valor que entra numa coleção não é acompanhado. Issue **#20**.
- [ ] **Constantes estáticas qualificadas** (`Classe.CONSTANTE`): viram origem desconhecida. Issue **#20**.
- [ ] **Métodos auxiliares e fluxo entre classes** (Controller → Service → DAO): o valor lido num método e usado em outro passa **sem aviso**. Issue **#52**, proposta para o **TCC 2** (25 h ou mais).
- [ ] **Sem análise de tipos:** destinos são reconhecidos pelo nome (`execute`, `exec`...). Gera falso positivo em métodos homônimos e falso negativo em APIs fora da lista (`JdbcTemplate`, JPA). Sem issue própria; registrado em `limitacoes.md` (2.3 e 2.4).
- [ ] **Critério de limitação único:** SQLI001 e XSS001 usam o critério amplo e as demais regras de fluxo, o restrito, então os números não são comparáveis. Decidir e retroportar. Issue **#21**.

**Regra metodológica:** qualquer mudança no motor exige uma **amostra nova e disjunta** do Benchmark para reavaliar; as amostras já vistas não podem ser usadas para ajustar.

---

## 3. Java/JDK para compilar as correções

O ciclo **corrigir → verificar** (#50) aplica a correção da IA numa cópia, **compila com `javac`** e roda o scanner de novo.

- [ ] **Instalar um JDK** (recomendado: 17) ou usar Docker (`eclipse-temurin:17`). Esta máquina só tem o **JRE 8**, sem `javac`. Decisão do autor, adiada.
- [ ] **Jars de servlet no classpath** (`javax.servlet`), para os exemplos compilarem.
- [ ] Casos do Benchmark dependem de classes do próprio Benchmark para compilar: decidir se a verificação vale só para `exemplos_dev/`.
- [ ] Hoje a correção só é **reanalisada pelo scanner** (`tools/piloto_ia_v2.py`, indicativo). No piloto de 16/11, 5 de 6 correções eliminaram o achado; nenhuma foi compilada.

---

## 4. IA (Gemini)

- [ ] **Cota:** chave gratuita com 20 requisições/dia e 5/minuto. Um pedido de explicação com o prompt v2 leva de 1 a 2 minutos. Alternativa em configuração: créditos do Google Cloud (provedor `vertex`, ainda **não validado**: falta `gcloud` e login). Issue **#25**.
- [ ] **Revisão humana das explicações:** 15 de 20 geradas (prompt v1); faltam 5 (casos 02, 09, 12, 18 e 19) e **a classificação humana de todas** (fidelidade, correção técnica, informação inventada, clareza). Issue **#15**.
- [ ] **Revisão humana do código corrigido** (prompt v2): nenhuma correção foi revisada por uma pessoa. Entra na fase **#48**.
- [x] **Auditoria das correções da IA (19/11):** prompt v3 e correções de referência dos 6 casos (`correcoes_referencia.md`).
- [ ] **Confirmar o reforço do v3 com a IA real** (`doFinal` uma vez no CRYPTO001): a requisição de 19/11 recebeu 503 nos dois modelos. Rodar `resultados/tmp/piloto_v3.py` (fora do Git) ou pedir a explicação na interface.
- [ ] **Compilar as correções de referência** quando houver JDK (#50); hoje só a sintaxe é verificada.
- [x] **Modelo no `.env`:** desde 19/11, `GEMINI_MODEL=gemini-3.5-flash-lite` e `GEMINI_MODEL_RESERVA=gemini-3.1-flash-lite` (alinhado ao outro projeto do autor).
- [ ] **Testar a reserva com a API real:** só foi verificada com modelos simulados; confirmar que os dois nomes de modelo são aceitos pela chave.
- [ ] **Sobrecarga do Google (503/504):** em 18/11 até um pedido mínimo falhou em 4 modelos. Há nova tentativa com espera (10 s e 30 s) em 503, mas não há solução do nosso lado; na banca, usar o cache ou "Abrir relatório salvo".
- [ ] **Causa do travamento com schema** (504 com schema estruturado no v2): contornado sem schema; a causa exata não foi verificada.
- [ ] **Por que a cota cita `gemini-3.6-flash`** se a requisição usa `gemini-3.5-flash`: não apurado; não muda o resultado.

---

## 5. Fases do plano pós-reunião

| Fase | Issue | Entrega | Situação |
|---|---|---|---|
| 0 | #44 | Teste de contrato do JSON | **Concluída** |
| 1 | #45 | Provedor de LLM, IA desligável | **Concluída** |
| 2 | #46 | Prompt com código corrigido | **Concluída** (piloto real: 6 de 6) |
| — | #55 | Explicação salva no JSON/CSV, cache | **Mergeada** (PR #56, 18/11); falta o teste no navegador |
| 3 | #47 | JSON Schema, severidade, confiança, OWASP, SARIF 2.1.0 | Próxima |
| 4 | #48 | Revisão humana na análise geral | Pendente (pedido da reunião) |
| 5 | #49 | Análise e apresentação do Benchmark | Pendente (pedido da reunião) |
| 6 | #50 | Corrigir → verificar (`javac`) | **Bloqueada** pelo JDK (seção 3) |
| 7 | #51 | Triagem de falsos positivos por LLM | Pendente; ganho esperado pequeno (FP = 0 nas regras de padrão) |
| 8 | #52 | Fluxo entre classes | Proposta: TCC 2 |

---

## 6. Avaliação no OWASP Benchmark

- [ ] **Cobertura baixa** das regras de fluxo (SQLI 2%, XSS e demais 0%): decidir como apresentar no texto, ou se o motor será ampliado (seção 2). Issue **#12**.
- [ ] **Ajustes pós-piloto** de HASH001 e CMDI001 reduzem a independência dessas medições: registrar a posição do orientador. Issue **#22**.
- [ ] **Reexecução da WEAKRAND001 na mesma amostra** (12/11, depois da correção do parser): confirmar com o orientador que é aceita. Não foi discutida na reunião de 14/11.
- [x] **Clonar o Benchmark nesta máquina** (`dados/benchmark/BenchmarkJava`, commit `1fa16b8`): feito em 18/11; os 21 arquivos da planilha de revisão foram encontrados.

---

## 7. Interface e ambiente

- [ ] **Smart App Control:** bloqueava a DLL do pandas 3.1.1; resolvido fixando `pandas==3.1.0`. Risco: outra dependência nativa atualizada pode ser bloqueada do mesmo jeito (diagnóstico em `como_executar.md`, seção 4).
- [ ] **`.env` em duas pastas:** a interface lê o `.env` da pasta onde roda; a cópia da pasta da branch não acompanha o original.
- [x] **Cabeçalho de `docs/como_executar.md`** atualizado em 18/11 (258 testes).
- [ ] **Interface não aberta em navegador real** em parte das verificações (vários testes usam `AppTest`).
- [ ] **Revalidar a instalação limpa** depois das mudanças de 16/11 (pandas fixado, provedores novos). Issue **#16**.

---

## 8. Texto do TCC e apresentação

- [ ] **Cronometrar a demonstração** com o autor apresentando. Atenção: a explicação da IA agora leva de 1 a 2 minutos; usar o cache ou um relatório salvo ("Abrir relatório salvo") na banca. Issue **#16**.
- [ ] **Atualizar o roteiro** `docs/demonstracao.md` com o código corrigido pela IA e o JSON salvo.
- [ ] **Parágrafo de privacidade:** o que é enviado à IA (trechos do código no v2), a opção `LLM_PROVIDER=nenhum` e o cache local.
- [ ] **Tabela com e sem triagem por LLM** (depende da fase #51).
- [ ] **Figuras:** diagrama de arquitetura (já existe em texto no README) e fluxo do ciclo corrigir → verificar.
- [ ] **Tag final de versão** no Git, depois da revisão humana e das últimas correções.

---

## 9. Concluído em 16/11/2026

- [x] Reunião de 14/11 registrada; escopo aprovado pelo orientador (#11 fechada).
- [x] Fase 0: teste de contrato do JSON (#44).
- [x] Fase 1: provedores de LLM (Gemini, Vertex, desligado) (#45).
- [x] Fase 2: prompt v2 com código corrigido; correção do 504; piloto real (#46).
- [x] Bloqueio do pandas pelo Smart App Control resolvido (pandas 3.1.0).
- [x] Explicação da IA salva no JSON e no CSV, "Abrir relatório salvo" e cache local (#55; mergeada em 18/11, PR #56).

## 10. Concluído em 18/11/2026

- [x] PR #56 mergeada na `main`.
- [x] 503 investigado (sobrecarga do Google); nova tentativa com espera e mensagem clara na interface.
- [x] README atualizado: estado, árvore e diagrama com `llm.py`, `correcao.py` e `cache_ia.py`.
- [x] Contagem de testes atualizada em `como_executar.md`; contradição sobre `PROMPT_MELHORIAS_TCC.md` corrigida em `decisoes.md`.
