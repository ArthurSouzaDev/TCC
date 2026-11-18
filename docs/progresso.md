# Progresso

## 2026-11-03

- **Marco e objetivo da sessão:** M1, M2 (não haviam sido feitos; estrutura só tinha arquivos vazios) e M3.
- **Decisões confirmadas:** parser tree-sitter (ver `decisoes.md`).
- **Arquivos alterados e commit:** `.gitignore`, `requirements.txt`, `exemplos_dev/01..06`, `src/{parser_java,fluxo,schemas,scanner}.py`, `src/regras/{base,sqli}.py`, `tests/test_{sqli,scanner,avaliador}.py`, `src/{relatorio,avaliador}.py`, `tools/piloto_benchmark.py`, `resultados/2026-11-03_piloto/`, `docs/{contrato_SQLI001,decisoes}.md`.
- **Verificações executadas e evidências:** `pytest` → 21 passed (M1: parser lista atribuições e chamadas com linha; M2: concatenado gera achado, parametrizado não, relatório registra regras executadas).
- **Informações relatadas ainda não verificadas:** o plano não informa se o orientador aprovou o recorte.
- **Pendências ou bloqueios:** decidir como tratar a cobertura 0% (opções em `decisoes.md`); fixar amostra final (depende dessa decisão); commit ainda não feito.
- **Próxima tarefa:** decidir o recorte frente à cobertura; depois M4 (IA).
- **Mudanças no escopo ou cronograma:** M1 a M3 foram feitos em 03/11 (atraso de ~1 semana frente ao plano); critério de M3 "fixar amostra final" fica bloqueado pela decisão de recorte.

## 2026-11-03 (M4/M5)

- **Marco e objetivo da sessão:** M4 e M5.
- **Decisões confirmadas:** manter o recorte e seguir (usuário).
- **Arquivos alterados e commit:** `src/{interpretador_ia,config}.py`, `app.py`, `tests/{test_interpretador,test_app}.py`, `tools/piloto_benchmark.py`, `resultados/2026-11-03_avaliacao_final/`, `requirements.txt`.
- **Verificações executadas e evidências:** `pytest` → 27 passed. Falha simulada da API mantém o relatório (teste). Chamada real ao Gemini: requisição aceita, resposta 403 (free tier indisponível no projeto). Avaliação final: cobertura 2%.
- **Informações relatadas ainda não verificadas:** aprovação do orientador do recorte.
- **Pendências ou bloqueios:** billing/chave da API; sem ela não há explicações reais nem revisão humana da IA; cobertura 2% a discutir com o orientador.
- **Próxima tarefa:** resolver API; M6 (análise de erros, documentação, README).
- **Mudanças no escopo ou cronograma:** nenhuma além do atraso já registrado.

## 2026-11-03 (validação do modelo)

- **Marco e objetivo da sessão:** M4, validar chamada real com `gemini-3.5-flash`.
- **Verificações executadas e evidências:** mesma falha 403 (projeto sem free tier). Cronologia completa em `decisoes.md`.
- **Pendências ou bloqueios:** billing ou chave de outro projeto.
- **Próxima tarefa:** reteste após a chave; M6 em paralelo.

## 2026-11-03 (API validada)

- **Marco e objetivo da sessão:** M4, validar a API após troca para conta PRO.
- **Decisões confirmadas:** causa do 403 era a conta free (usuário). Usar `gemini-3.5-flash` por ora.
- **Arquivos alterados e commit:** `docs/{decisoes,progresso}.md`, `resultados/2026-11-03_piloto_ia/`.
- **Verificações executadas e evidências:** 3.8-flash: 503 em 4 tentativas; 3.5-flash: ok, ID válido, 7,1 s. Evidência de M4 atendida (explicação vinculada a ID existente; falha da API mantém relatório).
- **Pendências ou bloqueios:** 3.8-flash sobrecarregado; `.env` ainda no 3.8; revisão humana da IA precisa de mais relatórios com achados.
- **Próxima tarefa:** M6 (análise dos 98 parciais, documentação, README).

## 2026-11-03 (M6)

- **Marco e objetivo da sessão:** M6, análise de erros e documentação. Modelo da IA alterado para `gemini-3.5-flash` no `.env` (usuário).
- **Arquivos alterados e commit:** `tools/analise_erros.py`, `resultados/2026-11-03_avaliacao_final/analise_erros.md`, `docs/{limitacoes,decisoes,progresso}.md`, `README.md`.
- **Verificações executadas e evidências:** análise gerada a partir do relatório real (100 arquivos); README conferido contra os comandos existentes.
- **Informações relatadas ainda não verificadas:** aprovação do orientador do recorte; comandos do README em instalação limpa (será o M7).
- **Pendências ou bloqueios:** cobertura 2% e 0/50 vulneráveis detectados; decidir com o orientador se amplia o suporte a `if`/`while` ou muda o corpus. Revisão humana da IA ainda não feita.
- **Próxima tarefa:** M7 (instalação limpa e ensaio), com modo sem API e caso não suportado na demonstração.

## 2026-11-03 (roadmap de vulnerabilidades)

- **Marco e objetivo da sessão:** planejamento a pedido do usuário: incluir mais vulnerabilidades nos planos totais.
- **Arquivos alterados e commit:** `docs/roadmap_vulnerabilidades.md` (novo), `README.md`, `docs/estrutura.md`, `docs/decisoes.md`.
- **Verificações executadas e evidências:** contagens por categoria/CWE extraídas do gabarito do Benchmark.
- **Pendências ou bloqueios:** aprovação do orientador. O PDF "Plano de Marcos do TCC 1" é externo e **não foi alterado**.
- **Próxima tarefa:** M7 (instalação limpa e ensaio).

## 2026-11-03 (M7)

- **Marco e objetivo da sessão:** M7, instalação limpa e ensaio; criar o plano TCC 1.1.
- **Decisões confirmadas:** plano TCC 1.1 com novas vulnerabilidades (usuário); uso de agentes para validar (usuário).
- **Arquivos alterados e commit:** `docs/{Plano_de_Marcos_TCC1.1,demonstracao,decisoes,progresso}.md`, `demo/`, `README.md`, `.gitignore`, `tools/analise_erros.py`.
- **Verificações executadas e evidências:** instalação limpa por agente independente (ver `decisoes.md`); `pytest` 27 passed após as correções; demo gerou `parcial` e `nao_suportado` como esperado.
- **Informações relatadas ainda não verificadas:** aprovação do orientador; correções não revalidadas em nova instalação limpa; demonstração não cronometrada com humano.
- **Pendências ou bloqueios:** aprovação do orientador (condiciona M8 a M10).
- **Próxima tarefa:** M8 (parametrizar piloto por CWE; HASH001 e WEAKRAND001), somente após a aprovação.

## 2026-11-03 (orquestração de agentes)

- **Marco e objetivo da sessão:** M7 concluído; delegação a 3 agentes (guia de execução, XSS, demais vulnerabilidades).
- **Arquivos alterados e commit:** `docs/como_executar.md` (agente), correções de README/parser/scanner, renomeação `docs/estrutura.md`, refactor das tools por CWE (`529f0f9`).
- **Verificações executadas e evidências:** `pytest` 27 passed; `--regras XXX` retorna mensagem e saída 2; erro de parsing mostra a linha.
- **Informações relatadas ainda não verificadas:** guia não testou a interface em navegador nem a IA real.
- **Pendências ou bloqueios:** agentes XSS e Fases A/B em andamento em worktrees; integração (merge, conflito esperado em `src/regras/__init__.py`) depois.
- **Próxima tarefa:** validar e integrar as entregas dos agentes.

## 2026-11-03 (XSS integrado)

- **Marco e objetivo da sessão:** antecipar XSS (decisão do autor) via agente; integrar.
- **Arquivos alterados e commit:** merge `aad6cc6` (XSS001, motor, testes, resultados); docs integradas (README, roadmap, limitações, plano 1.1, decisões).
- **Verificações executadas e evidências:** `pytest` 40 passed após o merge; exemplos XSS com o resultado esperado; revisão geral lista `['SQLI001', 'XSS001']`; métricas conferidas nos `metricas.json` (cobertura 0.0).
- **Informações relatadas ainda não verificadas:** o agente afirma não ter lido `.java` do Benchmark (não verificável por mim); aprovação do orientador.
- **Pendências ou bloqueios:** cobertura 0% em XSS; agente das Fases A e B ainda em andamento.
- **Próxima tarefa:** integrar a entrega das Fases A e B.

## 2026-11-03 (issues e GitHub)

- **Autorização do usuário:** commits, pushes, merges e issues conforme as demandas terminam.
- **Feito:** branch `ArthurSouzaDev/staghorn` publicada; busca da chave de API no histórico não encontrou nada (o `.env` nunca foi versionado). Issues criadas em `ArthurSouzaDev/TCC`: #1 a #10 (trabalho concluído, fechadas), #11 a #18 (pendentes/em andamento, abertas: aprovação do orientador, cobertura baixa, Fase A, Fase B, revisão humana da IA, cronometrar demo, modelo de IA final, rótulos do `analise_erros.py`).
- **Convenção daqui em diante:** cada demanda concluída ganha issue (fechada com evidência), commit, push e PR/merge para `main`.

## 2026-11-04 (Fases A e B integradas)

- **Marco e objetivo da sessão:** integrar a entrega do agente das Fases A e B (M8 a M10 do plano 1.1, adiantados).
- **Arquivos alterados e commit:** merge das Fases A e B (9 regras, contratos, exemplos, testes, resultados); README, roadmap, limitações, plano 1.1, decisões.
- **Verificações executadas e evidências:** `pytest` 116 passed; reexecução independente de 4 avaliações finais (idênticas) e 2 controles (inalterados).
- **Informações relatadas ainda não verificadas:** que o agente não leu `.java` do Benchmark; resultados de CMDI, PATH, LDAPI, XPATH e TRUST não reexecutados por mim; aprovação do orientador.
- **Pendências ou bloqueios:** orientador; revisão humana da IA (agora há relatórios com achados das regras de padrão); motor de fluxo (ramos, coleções).
- **Próxima tarefa:** PR/merge para `main`; issues; revisão humana da IA.

## 2026-11-04 (restante das fases)

- **Marco e objetivo da sessão:** M11/M12: reexecutar avaliações de fluxo, relatório de avaliação, preparar revisão da IA, revalidar instalação limpa, documentação.
- **Arquivos alterados e commit:** `tools/{revisao_ia,relatorio_avaliacao,analise_erros}.py`, `src/interpretador_ia.py` (sem retry em 429), `tests/test_interpretador.py`, `docs/{relatorio_avaliacao,como_executar,decisoes,progresso}.md`, `resultados/2026-11-04_revisao_ia/`.
- **Verificações executadas e evidências:** `pytest` 117 passed; reexecução das 5 avaliações de fluxo idêntica; instalação limpa revalidada por agente independente.
- **Informações relatadas ainda não verificadas:** interface em navegador; aprovação do orientador; por que a quota cita `gemini-3.6-flash`.
- **Pendências ou bloqueios:** chave de API em Free Tier (20 req/dia): 12 das 20 explicações da revisão faltam; revisão humana; demonstração cronometrada; orientador; motor de fluxo (#20); tag final.
- **Próxima tarefa:** após billing/cota, rodar `tools/revisao_ia.py` de novo (retoma só as falhas); revisor humano preenche a planilha.

## 2026-11-12

- **Marco e objetivo da sessão:** M11/M12: fixar o modelo de IA, retomar a revisão da IA e atualizar a documentação.
- **Decisões confirmadas:** modelo final `gemini-3.5-flash` (usuário).
- **Arquivos alterados e commit:** `README.md`, `docs/{limitacoes,como_executar,demonstracao,Plano_de_Marcos_TCC1.1,decisoes,progresso}.md`, `resultados/2026-11-04_revisao_ia/` (interpretações e planilha).
- **Verificações executadas e evidências:** `pytest` 117 passed; `tools/revisao_ia.py` rodado duas vezes (15 de 20 com explicação); scanner em `exemplos_dev/` (62 arquivos, 26 achados, todas as 11 regras com achado), confirmando o novo passo da demonstração.
- **Informações relatadas ainda não verificadas:** aprovação do orientador; por que a quota cita `gemini-3.6-flash`.
- **Pendências ou bloqueios:** 5 explicações (cota diária); classificação humana da planilha; cronometrar a demonstração; aprovação do orientador; tag final.
- **Próxima tarefa:** rodar `tools/revisao_ia.py` em outro dia; o autor preenche a planilha.
- **Mudanças no escopo ou cronograma:** nenhuma.

## 2026-11-12 (interface: revisão da IA e resultados)

- **Marco e objetivo da sessão:** M11/M12: páginas na interface para a revisão humana da IA e para os resultados no Benchmark (pedido do usuário).
- **Arquivos alterados e commit:** `pages/1_Revisão_da_IA.py`, `pages/2_Resultados_no_Benchmark.py`, `src/visualizacao.py`, `tests/test_visualizacao.py`, `app.py` (título), `README.md`, `docs/{como_executar,progresso,decisoes}.md`.
- **Verificações executadas e evidências:** `pytest` 121 passed (4 testes novos). Com `AppTest` e dados reais: página de revisão mostra 21/15/0 de 15, marca a linha 61 do BenchmarkTest00634, navega e salva (arquivo de teste apagado em seguida); página de resultados mostra 11 regras, 72% a 100% (padrão) e 0% a 2% (fluxo).
- **Informações relatadas ainda não verificadas:** interface aberta em navegador real.
- **Pendências ou bloqueios:** as mesmas da entrada anterior.
- **Próxima tarefa:** o autor faz a revisão humana pela nova página.

## 2026-11-12 (interface do scanner e CSV)

- **Marco e objetivo da sessão:** melhorar a seleção de regras, a visualização do relatório e o conteúdo do CSV (pedido do usuário).
- **Arquivos alterados e commit:** `app.py`, `src/{relatorio,scanner,visualizacao}.py`, `tests/{test_app,test_relatorio}.py`, `README.md`, `docs/{como_executar,decisoes,progresso}.md`.
- **Verificações executadas e evidências:** `pytest` 123 passed (testes de atalhos de regras, revisão dedicada, aba JSON e conteúdo/BOM dos CSVs). `AppTest` com `hash001/01_md5.java`: cartão `F-0001 · Hash fraco` com a linha 6 marcada.
- **Informações relatadas ainda não verificadas:** aparência em navegador real.

## 2026-11-12 (CSV de triagem)

- **Marco e objetivo da sessão:** dar utilidade própria ao CSV (pedido do usuário).
- **Arquivos alterados e commit:** `src/regras/guia.py` (novo), `src/relatorio.py`, `src/visualizacao.py` (usa o guia), `app.py`, `tests/test_relatorio.py`, `README.md`, `docs/{como_executar,decisoes,progresso}.md`.
- **Verificações executadas e evidências:** `pytest` 126 passed; scanner em `exemplos_dev/` gerou `achados.csv` com 26 linhas, todas com código da linha preenchido.
- **Informações relatadas ainda não verificadas:** abertura no Excel do usuário; mapeamento OWASP Top 10 conferido na fonte.

## 2026-11-12 (relatório completo em CSV)

- **Objetivo:** CSV da interface com o mesmo detalhe do JSON (pedido do usuário).
- **Arquivos alterados:** `src/relatorio.py`, `src/scanner.py`, `app.py`, `tests/{test_relatorio,test_scanner}.py`, `README.md`, `docs/{como_executar,decisoes,progresso}.md`.
- **Verificações:** `pytest` 127 passed; interface roda o exemplo sem erro; CSV de `01_concatenado` conferido seção por seção.

## 2026-11-12 (páginas identificadas como Benchmark)

- **Objetivo:** deixar claro que as páginas de revisão da IA e de resultados tratam do OWASP Benchmark, e não do código analisado na página do scanner (pedido do usuário).
- **Alterações:** páginas renomeadas para `pages/1_Benchmark_-_Revisão_da_IA.py` e `pages/2_Benchmark_-_Resultados.py` (menu lateral: "Benchmark - ..."); títulos com o prefixo "Benchmark:"; aviso no topo de cada página; legenda da página do scanner; README e `como_executar.md` (6.3, 6.4).
- **Verificações:** `pytest` 127 passed; as duas páginas abrem sem erro, com título e aviso.

## 2026-11-12 (destinos dentro de return)

- **Objetivo:** investigar SQL Injection e outras 3 vulnerabilidades não detectadas nos arquivos de teste do usuário.
- **Causa e correção:** parser ignorava `return` (e `throw`, campo/array, lambda) sem aviso; corrigido em `src/parser_java.py`.
- **Verificações:** `pytest` 139 passed (12 testes novos em `tests/test_construcoes_ocultas.py`); arquivos do usuário 7/7 e 5/5; regressão sobre todas as amostras do Benchmark: só WEAKRAND001 final mudou (94% → 91%), refeita em `resultados/2026-11-12_weakrand001_avaliacao_final_parser_v2`; `docs/relatorio_avaliacao.md` regenerado.
- **Pendente:** orientador validar a reexecução na mesma amostra.

## 2026-11-12 (vários arquivos na interface)

- **Objetivo:** permitir analisar vários arquivos de uma vez (pedido do usuário).
- **Arquivos:** `src/entrada.py` (novo), `app.py`, `tests/{test_entrada,test_app}.py`, `README.md`, `docs/{como_executar,decisoes,progresso}.md`.
- **Verificações:** `pytest` 146 passed (zip, caminho malicioso, nomes repetidos, nomes originais, filtro por arquivo na interface); os dois arquivos de teste do autor juntos: 12 achados, IDs F-0001 a F-0012, nomes originais no CSV.

## 2026-11-12 (limitações reescritas)

- **Objetivo:** documento único de limitações, incluindo os limites da IA (pedido do usuário).
- **Arquivo:** `docs/limitacoes.md` reescrito em 6 seções: resumo, scanner (o que é analisado, o que vira parcial, o que passa em silêncio, falsos positivos), regras, IA (cota 5/min e 20/dia, tamanho do relatório, prompt ainda de SQLi, o que é validado, privacidade), avaliação no Benchmark e interface. O conteúdo anterior foi incorporado; o histórico continua em `decisoes.md`.
- **Verificações:** fatos conferidos no código (`src/interpretador_ia.py`, `src/regras/*`, `tools/revisao_ia.py`) e por sondagem: `jdbcTemplate.query` passa sem aviso (destino fora da lista); `@RequestParam`, `String.format`, `StringBuilder` e método auxiliar viram parcial.

## 2026-11-12 (estrutura no README)

- **Objetivo:** atualizar a seção "Estrutura do repositório" do README para a estrutura atual (pedido do usuário).
- **Feito:** árvore refeita a partir de `git ls-files`: `pages/`, as 11 regras com tipo e CWE, `guia.py`, `comum.py`, `entrada.py`, `visualizacao.py`, `tools/` arquivo por arquivo, `resultados/` por tipo de pasta, `docs/` completo e o que nunca vai para o Git. `docs/estrutura.md` foi mantido como histórico do plano de 20/10.

## 2026-11-12 (caminho de um arquivo Java no README)

- **Objetivo:** atualizar o diagrama "caminho de um arquivo Java pelo projeto" e colocá-lo no README (pedido do usuário).
- **Feito:** diagrama refeito com o fluxo real: três entradas (linha de comando, interface com `src/entrada.py`, `tools/piloto_benchmark.py`) → `src/scanner.py` coordenando parser → fluxo → 11 regras → `schemas.py` → `relatorio.py` (JSON e dois CSVs, com `guia.py`) → IA, avaliador e interface → `tools/` e `pages/` (via `visualizacao.py`). Nova seção no README, com link no sumário; `docs/estrutura.md` atualizado com o mesmo diagrama; linha "Regras" da tabela de componentes corrigida (não é só SQL Injection).

## 2026-11-16 (reunião com o orientador e plano pós-reunião)

- **Marco e objetivo da sessão:** registrar a reunião de 14/11 e iniciar o plano de melhorias (`feature/update1.1`).
- **Decisões confirmadas:** orientador aprovou o escopo e a revisão humana geral; pediu correção de código pela IA e melhor apresentação do Benchmark. Autor aceitou a severidade; JDK a decidir.
- **Arquivos alterados e commit:** `docs/{decisoes,progresso,Plano_de_Marcos_TCC1.1}.md`. Issues #44 a #52 criadas; #11 fechada; #25 atualizada.
- **Verificações executadas e evidências:** linha de base `pytest` 143 passed, 3 failed (bloqueio do pandas pelo Controle de Aplicativos do Windows; o mesmo ocorre na `main`).
- **Pendências ou bloqueios:** JDK (fase 6, #50); cota do Gemini (#25, créditos do Google Cloud); Benchmark não clonado nesta máquina (fase 5).
- **Próxima tarefa:** fase 0 (#44) e fase 1 (#45).

## 2026-11-16 (fases 0 e 1)

- **Marco e objetivo da sessão:** fase 0 (#44, teste de contrato do JSON) e fase 1 (#45, provedor de LLM).
- **Arquivos alterados e commit:** `tests/test_contrato_json.py`, `tests/referencia/exemplos_dev.json`, `src/llm.py` (novo), `src/interpretador_ia.py`, `app.py`, `.env.example`, `tests/{test_llm,test_app}.py`, `README.md`, `docs/{como_executar,limitacoes,decisoes,progresso}.md`.
- **Verificações executadas e evidências:** `pytest` com o `.venv`: 214 passed e 4 falhas de ambiente (os 4 testes de interface, pandas bloqueado); com o Python do sistema, os 8 testes de interface passam. Remoção de um campo de `Achado` faz o teste de contrato falhar (conferido). Chamada real ao Gemini: 402 (créditos pré-pagos esgotados).
- **Informações relatadas ainda não verificadas:** resposta real com sucesso pela nova camada.
- **Pendências ou bloqueios:** créditos do Gemini (#25); modelo do `.env` diferente do documentado; JDK (#50).
- **Próxima tarefa:** fase 2 (#46), prompt v2 com correção de código.

## 2026-11-16 (fase 2: código corrigido pela IA)

- **Marco e objetivo da sessão:** PR #53 mergeada (fases 0 e 1); fase 2 (#46), pedido do orientador.
- **Arquivos alterados e commit:** `src/{interpretador_ia,correcao,schemas,relatorio}.py`, `app.py`, `tools/{piloto_ia_v2,revisao_ia}.py`, `tests/{test_correcao_ia,test_app,test_llm}.py`, `README.md`, `docs/{como_executar,limitacoes,decisoes,progresso}.md`.
- **Verificações executadas e evidências:** `pytest` com o `.venv`: 234 passed e 5 falhas de ambiente (os 5 testes de interface); com o Python do sistema, os 9 testes de interface passam. Teste de contrato inalterado (resultado do scanner igual). Piloto com IA simulada: ok.
- **Informações relatadas ainda não verificadas:** qualidade do código corrigido pela IA real (402 em todas as chamadas).
- **Pendências ou bloqueios:** créditos/chave do Gemini (#25); rodar `tools/piloto_ia_v2.py` quando houver cota; JDK (#50).
- **Próxima tarefa:** fase 3 (#47), schema, severidade e SARIF.

## 2026-11-16 (fase 2 validada com a IA real)

- **Objetivo:** resolver o 504 relatado pelo autor e fazer o piloto real do prompt v2.
- **Arquivos:** `src/{llm,interpretador_ia}.py`, `.env.example`, `tests/{test_llm,test_interpretador}.py`, `docs/{limitacoes,como_executar,decisoes,progresso}.md`, `resultados/2026-11-16_piloto_ia_v2/`.
- **Verificações:** `pytest` 245 passed pelo `.venv` (com o pandas 3.1.0 fixado). Piloto real: 6 de 6 com código corrigido em 83,7 s; o scanner deixou de sinalizar 5 de 6 na cópia corrigida.
- **Pendências:** revisão humana das correções (#48); compilação (#50, JDK).
- **Próxima tarefa:** fase 3 (#47).

## 2026-11-16 (explicação da IA salva, #55)

- **Objetivo:** não perder a explicação da IA no F5 nem gastar outra requisição (pedido do autor).
- **Arquivos:** `src/{schemas,relatorio,interpretador_ia,entrada,cache_ia}.py`, `app.py`, `tests/{test_salvar_ia,test_app,test_correcao_ia}.py`, `docs/{como_executar,limitacoes,decisoes,progresso}.md`.
- **Verificações:** `pytest` 257 passed pelo `.venv`.
- **Não verificado:** o envio do arquivo em "Abrir relatório salvo" num navegador real (o `AppTest` não simula upload; a lógica é testada em `test_salvar_ia.py`).

## 2026-11-16 (documento de pendências)

- **Objetivo:** reunir num documento tudo o que falta (pedido do autor).
- **Arquivos:** `docs/pendencias.md` (novo), `README.md`.
- **Conteúdo:** prioridades da entrega, motor de fluxo (#20, #21, #52), JDK (#50), IA (#25, #15), fases #47 a #52, Benchmark (#12, #22), ambiente, texto e apresentação (#16).

## 2026-11-18 (503 do Gemini e pendências de documentação)

- **Objetivo:** investigar o 503 relatado pelo autor, fazer o merge da PR #56 (pedido do autor) e fechar pendências de documentação.
- **Arquivos:** `src/interpretador_ia.py`, `app.py`, `tests/test_interpretador.py`, `README.md`, `docs/{como_executar,limitacoes,decisoes,pendencias,progresso}.md`.
- **Verificações:** teste real da API (7 requisições, pedido mínimo): 503/504 em 4 modelos, chave válida; `pytest` 258 passed.
- **Pendências:** tentar de novo a IA real quando o Google normalizar.
