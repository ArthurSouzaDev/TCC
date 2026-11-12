# Roteiro da demonstração (M7)

Duração-alvo: **8 a 9 minutos** (tempos são metas; a cronometragem real com a pessoa apresentando ainda **não foi feita**). Pré-requisito: seguir o README em ambiente limpo.

| # | Min | O que mostrar | Comando / ação | O que dizer |
|---|---|---|---|---|
| 1 | 0:00–1:00 | Problema e arquitetura | README, diagrama | Scanner próprio sem IA → relatório → IA explica → interface. A IA não detecta. |
| 2 | 1:00–2:30 | Caso com achado | `python -m src.scanner exemplos_dev/01_concatenado.java` | Fonte (linha 7), concatenação (8), destino (9). Relatório JSON rastreável. |
| 3 | 2:30–3:30 | Casos sem achado | `02_parametrizado`, `03_constante`, `04_redefinido` | Parametrizado, constante e redefinição não geram achado. |
| 4 | 3:30–5:00 | **Caso não suportado** | `python -m src.scanner demo/` | `demo/nao_suportado_if.java` é vulnerável de verdade, mas tem `if`: o estado é **parcial**, sem achado. Ausência de achado ≠ seguro. `nao_suportado_interface.java` → `nao_suportado`. |
| 5 | 5:00–6:00 | Interface sem API | `streamlit run app.py`, sem `.env` | Scanner e relatório funcionam; "Pedir explicação" mostra aviso e o relatório continua válido. |
| 6 | 6:00–7:00 | Interface com IA | Com `.env` (`gemini-3.5-flash`, modelo final), "Pedir explicação" no `01_concatenado` | Explicação vinculada ao ID `F-0001`; IDs inventados seriam rejeitados. |
| 7 | 7:00–7:30 | Regra de padrão (revisão geral) | `python -m src.scanner exemplos_dev/ --saida resultados/tmp/demo` e mostrar um achado de HASH001 ou WEAKRAND001 | As 11 regras rodam juntas; regras de padrão não dependem de fluxo. |
| 8 | 7:30–8:30 | Resultado honesto e próximos passos | `docs/relatorio_avaliacao.md` | Regras de padrão: 72% a 100% dos casos analisados, sem erros nos analisados. Regras de fluxo: 0% a 2% (motor linear). Próximo passo (TCC 2): junção de ramos no motor de fluxo. |

## Plano B
- API fora (ex.: 503 ou cota 429): usar o passo 5 e mostrar `resultados/2026-11-03_piloto_ia/interpretacao_gemini-3.5-flash.json` ou uma das explicações de `resultados/2026-11-04_revisao_ia/interpretacoes/`.
- A cota gratuita é de 20 requisições por dia: **não rode `tools/revisao_ia.py` no dia da apresentação**.
- Streamlit não abre: usar a linha de comando (passos 2 a 4).

## Arquivos da demonstração
`demo/nao_suportado_if.java` e `demo/nao_suportado_interface.java` ficam fora de `exemplos_dev/` para não alterar os testes nem a avaliação.
