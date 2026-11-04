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
