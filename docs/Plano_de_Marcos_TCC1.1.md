# Plano de Marcos do TCC 1.1: Scanner com IA e novas vulnerabilidades

03/11/2026 · Arthur Souza · **Rascunho, ainda não confirmado pelo orientador.**

Este plano **complementa** o "Plano de Marcos do TCC 1" (`Plano_de_Marcos_TCC1.pdf`, de 20/10/2026), que não foi alterado. Ele incorpora as vulnerabilidades de `roadmap_vulnerabilidades.md` ao cronograma, aproveitando que os marcos M1 a M6 do plano original foram executados antes das datas previstas.

## Ponto de partida (verificado em 03/11/2026)

| Item | Estado | Evidência |
|---|---|---|
| M1 Fundação | Feito | parser tree-sitter, contrato, 6 exemplos |
| M2 Regra e fluxo | Feito | `tests/test_sqli.py` |
| M3 Scanner e Benchmark | Feito, com resultado ruim | cobertura 2% (2/100), 0/50 vulneráveis detectados |
| M4 IA | Feito e validado em 1 caso | `gemini-3.5-flash`, `resultados/2026-11-03_piloto_ia/` |
| M5 Interface e avaliações | Interface feita; **revisão humana da IA pendente** | `app.py`; falta relatórios com achados |
| M6 Erros e documentação | Feito | `docs/limitacoes.md`, README |

Entrega: **15/12/2026**. Restam 6 semanas (~14 h por semana, ~84 h).

## Atualização de 04/11/2026

O trabalho dos marcos M8 a M10 (Fases A e B) e o XSS foram **executados antes das datas previstas** por agentes em paralelo: 11 regras, 116 testes. O M11 (revisão humana da IA) e a aprovação do orientador seguem pendentes. Resultados e ressalvas no README (seção 'Regras implementadas e resultados'). As datas dos marcos abaixo ficam como referência original.

## Atualização de 12/11/2026

| Marco | Estado |
|---|---|
| M7 | Feito (instalação limpa validada duas vezes); falta cronometrar a demonstração com o autor apresentando |
| M8 a M10 | Feitos (11 regras, 117 testes); **aprovação do orientador não registrada** (prazo do plano: 10/11) |
| M11 | Explicações da IA: 15 de 20 geradas com `gemini-3.5-flash`; 5 bloqueadas pela cota diária gratuita. **Classificação humana não feita** |
| M12 | Documentação atualizada (README, limitações, guia, demonstração); `relatorio_avaliacao.md` e `analise_erros.md` por regra gerados. Falta: tag final, após revisão humana e aprovação |

Modelo de IA final decidido: **`gemini-3.5-flash`**.

## Atualização de 16/11/2026 (reunião de 14/11)

O orientador **aprovou o escopo** e confirmou que o projeto pode ser entregue, com melhorias na apresentação: prompt da IA que sugere correção de código, melhor análise e apresentação dos dados do Benchmark e revisão humana dos artefatos também na análise geral. Plano de melhorias em fases (issues #44 a #52, branch `feature/update1.1`), detalhado em `decisoes.md` (14/11/2026):

| Fase | Issue | Entrega | Origem |
|---|---|---|---|
| 0 | #44 | Teste de contrato do JSON atual | Compatibilidade |
| 1 | #45 | Provedor de LLM (`LlmProvider`), Gemini padrão, IA desligável | Prompt de melhorias; cota (#25) |
| 2 | #46 | Prompt v2 com correção de código para as 11 regras | **Reunião** |
| 3 | #47 | JSON Schema, severidade, confiança, OWASP, SARIF 2.1.0 | Prompt de melhorias |
| 4 | #48 | Revisão humana na análise geral | **Reunião** |
| 5 | #49 | Análise e apresentação do Benchmark | **Reunião** |
| 6 | #50 | Corrigir → verificar (`javac`) | Prompt de melhorias; depende do JDK |
| 7 | #51 | Triagem de falsos positivos por LLM | Prompt de melhorias |
| 8 | #52 | Fluxo entre classes | Proposta: TCC 2 |

As decisões pendentes "orientador aprovar o recorte" e "aprovar as Fases A e B" ficam resolvidas.

## Mudanças em relação ao plano original

1. **Novas vulnerabilidades entram no TCC 1.1**, em fases (A, B e C do roadmap), **condicionadas à aprovação do orientador**. XSS (Fase C): **antecipado em 03/11/2026 por decisão do autor** (ver `decisoes/xss.md`); a regra XSS001 já foi implementada (cobertura 0% no Benchmark). O tratamento de contexto de saída fica para o TCC 2.
2. **Motivo técnico:** a SQLI001 tem cobertura de 2% no Benchmark por causa do recorte linear. Regras de padrão (Fase A) não dependem de fluxo; a hipótese (não medida) é que cubram mais casos. O piloto de cada regra mede isso.
3. **A revisão humana da IA** (M5) passa a usar relatórios das regras novas, que devem produzir achados.
4. **Mantidos:** scanner próprio sem IA, relatório JSON rastreável, avaliador com gabarito, avaliação separada de scanner e IA, amostra final disjunta do piloto, nenhuma regra ajustada olhando a amostra de avaliação.

## Marcos

| Marco | Período | Entrega | Horas |
|---|---|---|---|
| M7 Instalação limpa e ensaio | 03 a 09/11 | README validado do zero; demo cronometrada (caso não suportado e modo sem API) | ~8 |
| M8 Fase A (1): infraestrutura e HASH001 / WEAKRAND001 | 10 a 16/11 | `piloto_benchmark.py` por CWE; 2 regras com contrato, exemplos, testes e piloto | ~14 |
| M9 Fase A (2): CRYPTO001 / COOKIE001 e avaliação da fase | 17 a 23/11 | 2 regras; avaliação final das 4 regras de padrão em amostra disjunta | ~14 |
| M10 Fase B (1): CMDI001 / PATH001 | 24 a 30/11 | 2 regras de fluxo com piloto e avaliação | ~16 |
| M11 Revisão da IA e Fase B (2) | 01 a 07/12 | ~20 relatórios revisados por humano (critérios do plano original); LDAPI001 / XPATH001 / TRUST001 **só se houver folga** | ~16 |
| M12 Documentação, correções e entrega | 08 a 14/12 | análise de erros por regra, README final, tag no Git, pacote | ~16 |
| — | 15/12 | **Entrega do TCC 1.1** | — |

Total aproximado: 84 h.

## Passos de cada marco (resumo)

**M7.** Clone em pasta nova seguindo só o README (agente testador independente); corrigir o que falhar; preparar a demonstração com um caso não suportado e o modo sem API; registrar o tempo.
**M8.** Parametrizar `tools/piloto_benchmark.py` e `analise_erros.py` por categoria/CWE; para cada regra: `docs/contrato_<ID>.md`, exemplos rotulados à mão em `exemplos_dev/`, testes, piloto com semente fixa **sem ajustar a regra**.
**M9.** Idem para as duas regras restantes da Fase A; COOKIE001 exige detectar ausência de `setSecure(true)` (mudança de arquitetura prevista no roadmap). Avaliação final da fase em amostra disjunta do piloto.
**M10.** Regras de fluxo CMDI001 e PATH001 (fontes iguais às da SQLI001, novos destinos). Cobertura declarada, com a mesma limitação linear.
**M11.** Revisão humana da IA (fidelidade, correção técnica, informações inventadas, clareza), com relatórios separados dos usados para ajustar o prompt; Fase B restante só com folga.
**M12.** Análise de erros por regra (FP, FN, parciais), `docs/limitacoes.md` atualizado, README, congelar versões, tag.

## Evidência exigida

Nenhum marco é concluído sem evidência: teste executado, arquivo no repositório ou confirmação explícita. Cada regra nova só conta como entregue com contrato, testes e resultados de piloto e avaliação registrados, **mesmo que o resultado seja ruim**.

## Ordem de corte (se um marco atrasar)

1. Fase B restante (LDAPI001, XPATH001, TRUST001) sai do TCC 1.1.
2. CMDI001 / PATH001 viram TCC 2; fica só a Fase A.
3. Revisão humana da IA de 20 para 10 relatórios, declarando a limitação.
4. Simplificar a interface para exibir JSON e explicação.

A detecção própria nunca é trocada por detecção via IA. Se a aprovação do orientador não vier até 10/11, **M8 a M10 não começam** e o plano volta ao original (SQLI001 apenas), usando a folga para o M5 e a documentação.

## Riscos

| Risco | Sinal | Resposta |
|---|---|---|
| Regras de padrão também têm cobertura baixa | Piloto de HASH001 com cobertura < 50% | Documentar; não ampliar escopo; discutir com o orientador |
| Regra de ausência (COOKIE001) exige rastrear objetos | M9 sem teste passando em 20/11 | Cortar COOKIE001 |
| Falso positivo por falta de análise de tipos (`Random`, `Cipher`) | FP alto no piloto | Registrar como limitação; avaliar rastrear o tipo declarado |
| API de IA instável (503) ou cota gratuita (429: 5/min, 20/dia) | Erro em M11 | `tools/revisao_ia.py` é retomável e refaz só as falhas; relatório técnico segue sem IA |
| Semana com menos de 10 h | Ponto de controle de domingo | Aplicar o próximo corte da lista acima |

## Decisões pendentes

- [x] Orientador aprovar o recorte original (fluxo linear em um método) **e a antecipação do XSS**, já implementado (reunião de 14/11/2026)
- [x] Orientador aprovar a inclusão das Fases A e B no TCC 1.1 (reunião de 14/11/2026)
- [x] Escolher o modelo de IA final: **`gemini-3.5-flash`** (12/11/2026)
- [ ] Definir o tamanho da amostra final por regra após cada piloto

## Como usar o diário de progresso

Ao fim de cada sessão: uma entrada em `docs/progresso.md` (modelo do plano original), decisões e erros em `docs/decisoes.md`, e um commit.
