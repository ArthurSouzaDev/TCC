# Estrutura de pastas do projeto

Este documento explica para que serve cada pasta e arquivo do repositório `scanner-sqli-java`, o que entra em cada um e o que **não** deve entrar.

> **Estado em 20/10/2026:** estrutura planejada. As pastas são criadas no M1, mas a maior parte dos arquivos só passa a existir nos marcos indicados na coluna "Quando".

---

## Visão geral

```
scanner-sqli-java/
├── README.md
├── requirements.txt
├── .gitignore
├── .env.example
├── app.py
├── src/
│   ├── parser_java.py
│   ├── fluxo.py
│   ├── regras/
│   │   ├── base.py
│   │   └── sqli.py
│   ├── scanner.py
│   ├── schemas.py
│   ├── relatorio.py
│   ├── interpretador_ia.py
│   └── avaliador.py
├── tests/
├── exemplos_dev/
├── dados/
│   └── benchmark/
├── resultados/
└── docs/
    ├── contrato_SQLI001.md
    ├── decisoes.md
    ├── limitacoes.md
    ├── roadmap_vulnerabilidades.md
    └── progresso.md
```

O caminho de um arquivo Java pelo projeto é este (**atualizado em 12/11/2026**; versão mantida também no README):

```
 1. ENTRADA (código Java; nunca é executado)
 ┌──────────────────────────────┬──────────────────────────────────┬──────────────────────────────┐
 │ Linha de comando             │ Interface: app.py                │ Avaliação no Benchmark       │
 │ python -m src.scanner <pasta>│ exemplos, código colado, vários  │ tools/piloto_benchmark.py    │
 │ (ex.: exemplos_dev/, demo/)  │ .java ou .zip → src/entrada.py   │ (amostra de dados/benchmark/)│
 └──────────────┬───────────────┴────────────────┬─────────────────┴───────────────┬──────────────┘
                └────────────────────────────────┼─────────────────────────────────┘
                                                 ▼
 2. ANÁLISE (sem IA)               src/scanner.py  (coordena; arquivo por arquivo; IDs F-0001...)
                                                 │ para cada arquivo
                                                 ▼
          src/parser_java.py  ──────▶  src/fluxo.py  ──────▶  src/regras/ (11 regras)
          tree-sitter → métodos,       estado de cada          decide: achado, limitação
          instruções e linhas          variável (externa,      ou nada; um fluxo por regra
                                       conhecida, desconhecida)
                                                 │
                                                 ▼
                                   src/schemas.py: relatório técnico
                                   (achados, limitações, cobertura, versões)
                                                 │
 3. SAÍDAS                                       ▼
                         src/relatorio.py  (+ textos de src/regras/guia.py)
                         relatorio.json · relatorio.csv (completo) · achados.csv (triagem)
                                                 │
                ┌────────────────────────────────┼────────────────────────────────┐
                ▼                                ▼                                ▼
 4. USO   src/interpretador_ia.py       src/avaliador.py                 app.py (interface)
          Gemini explica os achados     TP/FP/TN/FN contra o             relatório em abas,
          (valida IDs; nunca detecta)   gabarito do Benchmark            explicação da IA e
                │                                │                       downloads
                ▼                                ▼
          tools/revisao_ia.py           resultados/<data>_<regra>_*/
          → resultados/                 metricas.json → tools/analise_erros.py
            2026-11-04_revisao_ia/                    → tools/relatorio_avaliacao.py
                │                                       → docs/relatorio_avaliacao.md
                └────────────────┬───────────────┘
                                 ▼
          pages/ (lidas por src/visualizacao.py; não executam nada)
          Benchmark - Revisão da IA · Benchmark - Resultados
```

---

## Arquivos na raiz

| Arquivo | Para que serve | Quando |
|---|---|---|
| `README.md` | Porta de entrada: o que é o projeto, stack, escopo, como instalar e executar. | M1 (completo no M6) |
| `requirements.txt` | Lista de dependências Python **com versões fixadas** (ex.: `pydantic==2.x.y`). Permite que outra pessoa reproduza o ambiente exato. | M1 |
| `.gitignore` | Diz ao Git o que **não** versionar: `.venv/`, `.env`, `__pycache__/`, saídas brutas grandes. | M1 |
| `.env.example` | Modelo das variáveis de ambiente, **sem valores reais**. Ex.: `GEMINI_API_KEY=coloque_sua_chave_aqui`. Quem clona o repositório copia para `.env` e preenche. | M4 |
| `app.py` | Interface Streamlit. Só apresenta: chama o scanner e o interpretador, mostra o relatório e a explicação lado a lado e exporta. **Não contém lógica de detecção.** | M5 |

**Regra importante:** o arquivo `.env` (com a chave real da API) nunca vai para o Git. Só o `.env.example` vai.

---

## `src/` — código do scanner

Todo o código Python do projeto. Cada arquivo tem **uma responsabilidade**, o que facilita testar e explicar no TCC.

### `src/parser_java.py` (M1)

Faz a ponte entre a biblioteca de parsing escolhida no piloto e o resto do projeto.

- Recebe o texto de um arquivo Java e devolve a AST.
- Preserva os números de linha (necessários para a evidência no relatório).
- Captura erros de sintaxe e devolve um estado claro (`erro_parsing`) em vez de quebrar.
- Esconde os detalhes da biblioteca: se um dia trocar de parser, só este arquivo muda.

**Não faz:** nenhuma decisão de segurança.

### `src/fluxo.py` (M2)

O motor de fluxo de dados. Percorre um método linha a linha e mantém a tabela de estado de cada variável:

| Estado | Significado |
|---|---|
| **externa** | O valor veio de uma fonte externa reconhecida (ex.: `request.getParameter`), direta ou indiretamente. |
| **conhecida** | O valor é constante ou foi redefinido com algo seguro. |
| **desconhecida** | Não foi possível determinar (ex.: retorno de um método auxiliar). Gera análise parcial. |

É **genérico**: não sabe nada de SQL. Isso permite reaproveitá-lo para XSS e outras vulnerabilidades no futuro.

### `src/regras/` (M2)

Onde ficam as regras de detecção. É aqui que mora a parte "própria" do scanner.

| Arquivo | Conteúdo |
|---|---|
| `base.py` | A interface `Regra` (id, CWE, nome, método `analisar`) e o registro `REGRAS`, que lista as regras disponíveis. É o que torna possível a revisão geral ou dedicada. |
| `sqli.py` | A regra SQLI001: lista de fontes, lista de destinos SQL, critério de achado e casos de análise parcial. Segue o contrato de `docs/contrato_SQLI001.md`. |

Uma vulnerabilidade nova (ex.: `xss.py`, `cmdi.py`, `hash.py`) entra como um arquivo novo nesta pasta mais uma linha no registro, sem alterar o scanner. As vulnerabilidades planejadas, por fase, estão em `docs/roadmap_vulnerabilidades.md`.

**Proibido aqui:** consultar rótulos, nomes de arquivo ou IDs do OWASP Benchmark. A regra precisa funcionar só olhando o código.

### `src/scanner.py` (M3)

O coordenador. Recebe um arquivo ou uma pasta, chama o parser, o fluxo e as regras escolhidas e monta o relatório.

- Funciona **sem IA** e sem internet.
- Se um arquivo falhar, registra o erro e segue para os próximos.
- Registra quais regras foram executadas.

### `src/schemas.py` (M3)

Os modelos Pydantic que definem o formato exato do relatório técnico e da explicação da IA (campos, tipos, obrigatórios). Funciona como um contrato: se algum dado não tiver o formato esperado, o erro aparece na hora.

### `src/relatorio.py` (M3)

Exporta o relatório em JSON (o "log" que a IA interpreta) e em CSV (para planilhas de avaliação).

### `src/interpretador_ia.py` (M4)

Envia o relatório para a API de IA e recebe uma explicação por achado.

- Valida a resposta: IDs inventados ou duplicados são rejeitados.
- Nunca altera o relatório original.
- Registra prompt, modelo, entrada, saída bruta, tempo e erros.
- Se a API falhar, o relatório técnico continua disponível.

### `src/avaliador.py` (M3)

Compara os achados do scanner com o gabarito do Benchmark e calcula TP, FP, TN, FN, precisão, recall, F1, taxa de falsos positivos e cobertura.

É o **único** arquivo que lê o gabarito. Fica separado das regras justamente para garantir que a detecção não "cole" a resposta.

---

## `tests/` — testes automatizados (M2 em diante)

Testes com `pytest` que comprovam que o código faz o que deveria. São a **evidência** exigida para marcar um marco como concluído.

Exemplos do que entra aqui:

- `test_parser.py`: o parser encontra a atribuição e a chamada na linha certa.
- `test_fluxo.py`: a redefinição com constante limpa o estado "externa".
- `test_sqli.py`: o exemplo concatenado gera achado; o parametrizado não.
- `test_scanner.py`: um arquivo malformado não derruba o lote.
- `test_avaliador.py`: o cálculo bate com o exemplo 3/1/4/2 do roadmap.

Para rodar: `.venv\Scripts\python.exe -m pytest`.

---

## `exemplos_dev/` — exemplos de desenvolvimento (M1)

Arquivos Java **pequenos, escritos por você e rotulados à mão**. São usados para desenvolver e testar as regras.

Cada arquivo traz no topo o resultado esperado, por exemplo:

```java
// Esperado: achado SQLI001 (fonte linha 3, destino linha 5)
```

Os 5 iniciais do M1:

| Arquivo | Esperado |
|---|---|
| `01_concatenado.java` | Achado |
| `02_parametrizado.java` | Sem achado |
| `03_constante.java` | Sem achado |
| `04_redefinido.java` | Sem achado |
| `05_metodo_auxiliar.java` | Análise parcial |

Aqui você pode ajustar e acrescentar casos à vontade. Esta pasta existe para errar e corrigir.

---

## `dados/benchmark/` — dados de avaliação (M3)

Cópia do OWASP Benchmark Java, **com o commit fixado e registrado**, filtrada para CWE 89.

- É usada **apenas na avaliação**, nunca para ajustar as regras.
- O commit usado fica anotado em `docs/decisoes.md` para que o resultado possa ser reproduzido.
- Pode ser grande; avalie colocar no `.gitignore` e registrar só o commit e o comando para baixar.

**Por que separada de `exemplos_dev/`:** se as regras forem ajustadas olhando os casos do Benchmark, as métricas deixam de medir o scanner e passam a medir o quanto ele foi ajustado para aqueles casos. Manter as pastas separadas protege a validade da avaliação.

---

## `resultados/` — saídas geradas (M3 em diante)

Tudo o que o projeto **produz** ao ser executado:

- Relatórios técnicos em JSON e CSV.
- Métricas do avaliador.
- Planilha de revisão humana das explicações da IA.
- Registros das chamadas à IA (prompt, resposta bruta, tempo).

Sugestão de organização por execução:

```
resultados/
├── 2026-11-07_piloto/
│   ├── relatorio.json
│   ├── relatorio.csv
│   └── metricas.json
└── 2026-11-21_avaliacao_final/
    └── ...
```

Os resultados finais que aparecem no TCC devem ser versionados. Saídas de teste do dia a dia podem ficar fora do Git.

---

## `docs/` — documentação (M1 em diante)

| Arquivo | Conteúdo | Quando |
|---|---|---|
| `contrato_SQLI001.md` | Definição exata da regra: fontes, destinos, propagação, redefinição, o que não sinaliza e o que vira parcial. É a especificação que o `sqli.py` implementa. | M1 |
| `decisoes.md` | Cada decisão importante com data e justificativa: parser escolhido e por quê, commit do Benchmark, modelo de IA, cortes de escopo. Vira material direto para o texto do TCC. | M1 em diante |
| `progresso.md` | Diário de sessões no modelo do plano: data, horas, o que mudou, evidências, próxima tarefa. Permite retomar o trabalho em qualquer chat. | M1 em diante |

---

## Pastas que não vão para o Git

| Pasta ou arquivo | Por quê |
|---|---|
| `.venv/` | Ambiente virtual local; cada máquina recria com `requirements.txt`. |
| `.env` | Contém a chave da API. Vazá-la expõe sua conta. |
| `__pycache__/`, `.pytest_cache/` | Arquivos temporários gerados pelo Python e pelo pytest. |

Conteúdo mínimo sugerido para o `.gitignore`:

```
.venv/
.env
__pycache__/
.pytest_cache/
resultados/tmp/
```

---

## Criar a estrutura no M1

No Windows (PowerShell), a partir da pasta do projeto:

```powershell
mkdir src, src\regras, tests, exemplos_dev, dados\benchmark, resultados, docs
New-Item src\__init__.py, src\regras\__init__.py -ItemType File
New-Item docs\contrato_SQLI001.md, docs\decisoes.md, docs\progresso.md -ItemType File
```

Os arquivos `__init__.py` (vazios) fazem o Python tratar `src` e `src/regras` como pacotes, permitindo comandos como `python -m src.scanner`.