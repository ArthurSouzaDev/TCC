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
