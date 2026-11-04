# Decisão: XSS (CWE 79) entra agora, não no TCC 2

Data da decisão: 03/11/2026 · Decidiu: Arthur Souza (autor).

Este arquivo é um **diário**: registra a decisão, as tentativas, os erros e os resultados, inclusive os ruins, com data.

## Decisão

O plano de 20/10/2026 deixava XSS (CWE 79) como trabalho do TCC 2, por exigir tratar contexto de saída. Em 03/11/2026 o autor decidiu implementar a regra **XSS001** agora, como segunda regra plugável, com o mesmo processo da SQLI001 (contrato antes do código, exemplos rotulados à mão, testes, piloto com semente fixa e avaliação final em amostra disjunta).

## Motivos

- O motor de fluxo já é genérico (`src/fluxo.py`); XSS é a segunda regra de fluxo "fonte -> destino" e exercita a arquitetura plugável.
- O XSS é a categoria do Benchmark com mais casos depois de SQLi (455 casos: 246 vulneráveis, 209 seguros), o que dá uma segunda base de avaliação.
- Ter duas regras ajuda a mostrar, no TCC, que a arquitetura generaliza.

## Riscos

1. **Aprovação do orientador pendente.** O escopo do TCC 1 é SQL Injection (README, "Escopo e limites"). A ampliação foi decidida pelo autor e **ainda não foi aprovada pelo orientador**. Se o orientador não aprovar, a regra deve ser tratada como trabalho exploratório/extra, sem entrar nos resultados oficiais do TCC 1.
2. **Complexidade do contexto de saída.** XSS correto depende do contexto (conteúdo HTML, atributo, JavaScript, URL, CSS). Esta versão trata só "saída HTML genérica" e não distingue contexto (ver contrato). Isso causa falsos negativos quando um codificador de contexto errado é aplicado.
3. **Cobertura baixa esperada.** O recorte linear (sem `if`/`for`/`while`/`switch`, sem métodos auxiliares) deixou a SQLI001 com 2% de cobertura no Benchmark. Espera-se resultado parecido para XSS. Isso é uma hipótese, não um resultado; será medido e relatado.
4. **Tempo.** Prazo do TCC 1 inalterado; a regra consome tempo do M6/M7.
5. **Mudança no motor.** Foi necessário um gancho genérico de sanitizador no motor (ver diário); risco de regressão, mitigado pelos testes existentes.

## Alternativas consideradas

- **Manter XSS no TCC 2** (plano original): menor risco de escopo, mas deixa o TCC 1 com uma só regra.
- **Implementar regras de padrão (HASH001, WEAKRAND001...)**: mais simples e provavelmente com maior cobertura (hipótese não medida, ver `docs/roadmap_vulnerabilidades.md`), mas não exercita o fluxo com sanitizadores.
- **Implementar XSS com tratamento completo de contexto**: descartado por custo; fica como trabalho futuro.

## O que muda no plano

- XSS001 sai da "Fase C / TCC 2" do `docs/roadmap_vulnerabilidades.md` e passa a existir (v0.1.0, HTML genérico). O roadmap e `docs/limitacoes.md` **não** foram editados nesta tarefa; o orquestrador integra.
- Contrato novo: `docs/contrato_XSS001.md`.
- Critério de avaliação inalterado: precisão/recall só sobre casos concluídos; cobertura sempre declarada; amostra final disjunta do piloto.
- Pendência: apresentar a decisão ao orientador e registrar a resposta aqui.

## Diário

### 2026-11-03 · Ambiente da worktree
A worktree foi criada a partir de um commit antigo (`82cf7d5`), sem `src/fluxo.py`, `tools/` nem `tests/`. Para trabalhar, a branch da worktree foi atualizada por fast-forward até `ArthurSouzaDev/staghorn` (`529f0f9`), que contém o estado descrito no briefing. Não houve conflito. O Benchmark e o `.venv` ficam no repositório principal e são usados por caminho absoluto.

### 2026-11-03 · Contrato escrito antes do código
`docs/contrato_XSS001.md` foi escrito antes de `src/regras/xss.py`. Fontes, destinos e sanitizadores vêm da documentação da Servlet API e da OWASP (XSS Prevention Cheat Sheet, Java Encoder, ESAPI). Nenhum `.java` do Benchmark foi aberto.

### 2026-11-03 · Decisão de projeto: gancho de sanitizador no motor
O motor só conhecia fontes. Para o valor escapado virar "conhecido" foi acrescentado, de forma genérica e retrocompatível, `Regra.sanitizador(expr)` e o parâmetro opcional `sanitizadores` em `analisar_fluxo`. O motor continua sem nada específico de XSS ou SQL.

Efeito colateral evitado: com um único fluxo para todas as regras, um sanitizador de XSS tornaria "conhecido" um valor que continuaria perigoso para SQL (falso negativo em SQLI001 na revisão geral). Por isso o scanner passou a rodar **um fluxo por regra**, cada um só com as fontes e sanitizadores da própria regra. Para SQLI001 isso não muda nada, pois suas fontes são as mesmas.

### 2026-11-03 · Decisão de projeto: como reconhecer o receptor de escrita
Sem análise de tipos, `print`/`write`/`append` casariam com `System.out` e `StringBuilder`. A regra só considera destino o receptor que vem de `getWriter()`/`getOutputStream()` (direto ou via variável local atribuída uma vez). Alternativa descartada: reconhecer pelo nome da variável (`out`), por ser heurística frágil.

### 2026-11-03 · Erro meu no contrato, pego pelo teste (antes do piloto)
O primeiro rascunho do contrato dizia que um valor passado por codificador **não reconhecido** (ex.: `forJavaScript`) "continua externo e sinalizado". O motor trata chamada que não é fonte nem sanitizador como valor **desconhecido**, então o resultado correto é limitação (arquivo `parcial`), não achado. O teste `test_codificador_de_outro_contexto_nao_e_sanitizador` falhou por isso; o erro estava no texto do contrato, não no código. Contrato corrigido (o motor não foi alterado para "propagar" valores por chamadas desconhecidas, para manter a regra conservadora e igual à SQLI001). Também falhou o meu teste de isolamento SQL/XSS (esperava 2 achados; o correto é 1 achado + 1 limitação), corrigido pelo mesmo motivo.

### 2026-11-03 · Testes existentes que dependiam do número de regras
Com a segunda regra registrada, dois testes antigos quebraram (não por defeito do motor): `tests/test_sqli.py::test_selecao_dedicada_e_geral` usava `XSS001` como exemplo de "regra desconhecida" (trocado por `REGRA_INEXISTENTE`) e `tests/test_interpretador.py` rodava a revisão geral sobre `exemplos_dev/` (que agora tem subpasta `xss/` e a regra nova); passou a usar `analisar_pasta(EX, ["SQLI001"])`. Nenhuma asserção foi enfraquecida. `pytest`: 40 passed.

### 2026-11-03 · Piloto no Benchmark (semente 42, 10 vulneráveis + 10 seguros, CWE 79)
Comando: `tools/piloto_benchmark.py --cwe 79 --regras XSS001 --n 10 --semente 42 --saida resultados/2026-11-03_xss_piloto`.
Resultado: **20/20 `parcial`, nenhum achado. TP=FP=TN=FN=0, cobertura 0%** (precisão, recall e F1 indefinidos). `tools/analise_erros.py`: `if` em 19 dos 20 arquivos, `while` em 1, `switch` em 1; escrita na resposta com valor de origem indeterminada (`getWriter`) em 18 e `format` em 1.
A regra **não foi alterada** depois do piloto, então a amostra de avaliação final não foi refeita.

### 2026-11-03 · Avaliação final (semente 2026, 50 + 50, disjunta do piloto)
Comando: `--n 50 --semente 2026 --excluir resultados/2026-11-03_xss_piloto/metricas.json --saida resultados/2026-11-03_xss_avaliacao_final`.
Resultado: **100/100 `parcial`, nenhum achado. TP=FP=TN=FN=0, cobertura 0%.** `if` em 85 arquivos, `while` em 14, `switch` em 4; escrita de origem indeterminada em 83 (`getWriter`) e 7 (`format`). Nenhuma das 50 amostras vulneráveis foi sinalizada: **o recorte linear não consegue concluir nenhum caso do Benchmark para XSS** (hipótese de cobertura baixa confirmada, e pior que a da SQLI001, que teve 2%). É um resultado negativo real, não erro de medição. Não foi lido nenhum `.java` do Benchmark para investigar; só as saídas agregadas de `analise_erros.py`.

Nota sobre a ferramenta: os rótulos de `tools/analise_erros.py` falam em "consulta" (herdado da SQLI001); para XSS leia "valor escrito na resposta". Não alterei a ferramenta.

## Limitações

1. **Cobertura 0% no Benchmark** (piloto 0/20, avaliação final 0/100). Sem casos concluídos, não há TP/FP/TN/FN; precisão, recall e F1 não são calculáveis. A qualidade da regra só foi verificada nos 5 exemplos rotulados à mão e nos testes.
2. **Fluxo linear em um único método:** `if`, `for`, `while`, `do`, `switch`, `try-with-resources`, `synchronized` não são percorridos; `catch`/`finally` só invalidam variáveis. Foi a causa principal da cobertura nula (`if` em 85% das amostras finais).
3. **Contexto de saída não distinguido:** HTML genérico. Um codificador HTML é aceito em qualquer contexto, o que pode ocultar XSS em atributo sem aspas, JavaScript ou URL (falso negativo). `Content-Type` ignorado (possível falso positivo).
4. **Sanitizadores por lista fixa de nomes**, sem verificar o tipo do receptor. Codificadores de outros contextos e métodos próprios resultam em valor desconhecido (parcial).
5. **Destinos só pelo escritor da resposta** (`getWriter()`/`getOutputStream()` direto ou em variável atribuída uma vez). Escritor recebido como parâmetro, campo ou `JspWriter out` não é reconhecido; também não há `sendError`, `setHeader`, `sendRedirect`, `RequestDispatcher` nem frameworks (Spring MVC, JSP/EL).
6. **Só XSS refletido** dentro de um método; sem XSS armazenado nem baseado em DOM.
7. **Sem análise entre métodos, campos ou parâmetros**; ternário, métodos de `String`, arrays e coleções resultam em valor desconhecido.
8. **Aprovação do orientador pendente** para ampliar o escopo do TCC 1.
9. **Mudança no motor:** um fluxo por regra (em vez de um fluxo compartilhado). Cobertura de testes cobre SQLI001 e XSS001, mas não houve medição de desempenho; o custo cresce linearmente com o número de regras.

## Próximos passos sugeridos (não feitos)

- Decidir com o orientador: manter XSS001 como extra com cobertura declarada, ou priorizar suporte a `if`/ternário (afetaria SQLI001 e XSS001) e reamostrar com **nova semente disjunta**.
- Integrar esta decisão em `docs/decisoes.md`, `docs/limitacoes.md`, `docs/roadmap_vulnerabilidades.md` e `README.md` (feito pelo orquestrador).
