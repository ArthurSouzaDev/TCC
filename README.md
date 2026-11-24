# Scanner de vulnerabilidades Java com interpretação por IA

Scanner estático **próprio**, escrito em Python, que sinaliza possíveis vulnerabilidades em código Java: começou por **SQL Injection (CWE 89)** e hoje tem 11 regras (injeções, XSS, criptografia, hash e aleatoriedade fracos, cookie sem `Secure`). Ele gera um relatório técnico estruturado, e uma IA lê esse relatório para explicar os achados em linguagem acessível.

Projeto de TCC 1 de Arthur Souza. Entrega prevista para **15/12/2026**.

> **Estado em 18/11/2026:** scanner próprio com 11 regras (SQLI001, XSS001 e Fases A/B) sem IA, relatório JSON/CSV, avaliador, interpretação por IA com **código corrigido sugerido** (prompt v2; modelo final: `gemini-3.5-flash`; provedor configurável e IA desligável), explicação salva no JSON e interface Streamlit implementados e testados (258 testes no `pytest`). O que falta está em [docs/pendencias.md](docs/pendencias.md). **Resultado no OWASP Benchmark:** regras de padrão analisam de 72% a 100% dos casos, sem erros nos casos analisados; regras de fluxo analisam de 0% a 2% (motor linear; ver [docs/limitacoes.md](docs/limitacoes.md)). Plano em vigor: [docs/Plano_de_Marcos_TCC1.1.md](docs/Plano_de_Marcos_TCC1.1.md). **Pendentes (dependem de pessoas):** aprovação do orientador do escopo ampliado, classificação humana das explicações da IA e cronometragem da demonstração. Guia passo a passo: [docs/como_executar.md](docs/como_executar.md).

---

## Sumário

- [Visão geral da arquitetura](#visão-geral-da-arquitetura)
  - [Caminho de um arquivo Java pelo projeto](#caminho-de-um-arquivo-java-pelo-projeto)
- [O que são "os logs" neste projeto](#o-que-são-os-logs-neste-projeto)
- [O que o projeto não é](#o-que-o-projeto-não-é)
- [Stack](#stack)
- [Estrutura do repositório](#estrutura-do-repositório)
- [Primeira regra: SQLI001 (rascunho)](#primeira-regra-sqli001-rascunho)
- [Formato do relatório técnico](#formato-do-relatório-técnico)
- [Escopo e limites](#escopo-e-limites)
- [Avaliação](#avaliação)
- [Como executar](#como-executar)
- [Visão futura](#visão-futura)
- [Plano e marcos](#plano-e-marcos)
- [Princípios do projeto](#princípios-do-projeto)
- [Referências](#referências)

---

## Visão geral da arquitetura

```
 Código Java          Scanner próprio            Relatório técnico           Camada de IA            Interface
 (não executado) ──▶  parser + fluxo + regras ──▶ JSON/CSV de achados   ──▶  explica os achados ──▶  relatório + explicação
                      (sem IA)                    ("os logs")                (não detecta nada)      lado a lado, exportável
```

| Componente | Responsabilidade |
|---|---|
| **Parser** | Ler o código Java e obter a árvore sintática (AST), com linhas e erros de sintaxe. Usa uma biblioteca auxiliar. |
| **Fluxo de dados** | Acompanhar, dentro de um método, de onde vem o valor de cada variável. |
| **Regras** | Decidir se há possível vulnerabilidade (11 regras, de fluxo e de padrão). Lógica escrita neste projeto. |
| **Relatório técnico** | Registrar achados, evidências, versões e cobertura. Funciona sem IA. |
| **Interpretador de IA** | Explicar achados já existentes. Não cria, remove nem altera achados. |
| **Interface** | Mostrar o relatório original e a explicação separadamente; exportar. |

**A IA não é o motor de detecção.** Ferramentas como Semgrep, SonarQube e ModSecurity servem apenas como inspiração de design (formato de relatório, organização por CWE, apresentação de evidências). Elas não são instaladas nem chamadas pelo projeto.

### Caminho de um arquivo Java pelo projeto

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
          via src/llm.py (provedor):    TP/FP/TN/FN contra o             relatório em abas,
          explica e sugere código       gabarito do Benchmark            explicação, diff da
          corrigido (valida IDs e                │                       correção (correcao.py),
          linhas; nunca detecta;                 │                       downloads e "abrir
          cache em src/cache_ia.py)              │                       relatório salvo"
                │                                │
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

- A **detecção** (etapa 2) é toda feita por código do projeto, sem IA. O parser só fornece a estrutura do código; fontes, destinos e critérios ficam em `src/regras/`.
- As três entradas usam o **mesmo** `src/scanner.py`; a interface só prepara os arquivos (`src/entrada.py`) e a avaliação só sorteia a amostra.
- A IA (etapa 4) recebe o relatório pronto e explica achados que já existem, sugerindo código corrigido (não verificado); se ela falhar, o relatório continua válido. Com `LLM_PROVIDER=nenhum`, nada é enviado.
- As páginas do Benchmark só leem o que está em `resultados/`.

## O que são "os logs" neste projeto

"Os logs" que a IA interpreta são **o relatório de achados gerado pelo próprio scanner**: IDs de achado, versão das regras, arquivo, linhas, trecho de evidência e cobertura da análise.

- **Não** são logs operacionais (erros, stack traces, andamento). Esses ficam em arquivo separado, só para depurar o scanner.
- **Não** são logs de acesso ou tráfego de uma aplicação.

## O que o projeto não é

- Não é WAF, IDS/IPS nem detector de ataques em tempo real.
- Não analisa requisições HTTP nem datasets de tráfego.
- Não corrige código automaticamente.
- Não pretende substituir ferramentas profissionais de análise estática.

## Stack

| Camada | Tecnologia | Status |
|---|---|---|
| Linguagem | Python 3 | Implementado |
| Parsing de Java | `tree-sitter` + `tree-sitter-java` (escolhido no piloto; ver `docs/decisoes.md`) | Implementado |
| Esquemas e validação | Pydantic | Implementado |
| Interface | Streamlit (local) | Implementado |
| Formatos de saída | JSON (relatório técnico completo); CSV para Excel: `relatorio.csv` (relatório completo, em seções) e `achados.csv` (tabela de triagem e correção) | Implementado |
| IA para interpretação | Gemini via `google-genai` (provedor padrão, escolhido em `LLM_PROVIDER`; `nenhum` desliga a IA); modelo em `GEMINI_MODEL` e reserva em `GEMINI_MODEL_RESERVA`; **desde 19/11/2026: `gemini-3.5-flash-lite`, reserva `gemini-3.1-flash-lite`** (a revisão #15 usou `gemini-3.5-flash`) | Implementado; 15 de 20 explicações da revisão geradas (prompt v1). Código corrigido: prompt v2 (16/11/2026) e v3 (19/11/2026, compilável, null-safety, imports; ver docs/correcoes_referencia.md); piloto real do v3 em 19/11 cumpriu os requisitos nos 6 casos auditados, com um erro de execução (doFinal duplicado) corrigido na diretriz |
| Testes | pytest | Implementado |
| Versionamento | Git | Implementado |
| Dados de avaliação | OWASP Benchmark Java, commit fixado, filtro por CWE de cada regra | Implementado |

O parser fornece apenas a estrutura do código. Fontes, destinos, propagação e critérios de SQL Injection são implementados neste projeto.

## Estrutura do repositório

Estado em 12/11/2026 (arquivos versionados no Git).

```
TCC/
├── README.md
├── LICENSE
├── requirements.txt                 # dependências com versões fixadas
├── .gitignore                       # ignora .venv/, .env, resultados/tmp/, dados/benchmark/BenchmarkJava/
├── .env.example                     # modelo do .env (LLM_PROVIDER, GEMINI_API_KEY, GEMINI_MODEL, GEMINI_MODEL_RESERVA), sem segredos
│
├── app.py                           # interface Streamlit: página do scanner (um ou vários .java/.zip)
├── pages/                           # páginas extras da interface, sobre o OWASP Benchmark
│   ├── 1_Benchmark_-_Revisão_da_IA.py   # revisão humana das explicações da IA
│   ├── 2_Benchmark_-_Resultados.py      # cobertura e métricas de cada regra no Benchmark
│   └── 3_Leitor_de_achados.py           # abre um achados.csv: filtros, correção da IA e triagem
│
├── src/                             # código do projeto
│   ├── parser_java.py               # adapta o tree-sitter: métodos, instruções e expressões, com linhas
│   ├── fluxo.py                     # motor de fluxo: estado das variáveis (externa, conhecida, desconhecida)
│   ├── regras/                      # uma regra plugável por vulnerabilidade
│   │   ├── base.py                  # interface Regra e registro REGRAS
│   │   ├── comum.py                 # partes compartilhadas pelas regras das Fases A e B
│   │   ├── guia.py                  # textos por regra: o que significa, como corrigir, OWASP, referência
│   │   ├── sqli.py                  # SQLI001 · SQL Injection (CWE 89) · fluxo
│   │   ├── xss.py                   # XSS001 · Cross-Site Scripting (CWE 79) · fluxo
│   │   ├── cmdi.py                  # CMDI001 · Injeção de comando (CWE 78) · fluxo
│   │   ├── pathtraver.py            # PATH001 · Path traversal (CWE 22) · fluxo
│   │   ├── ldapi.py                 # LDAPI001 · Injeção LDAP (CWE 90) · fluxo
│   │   ├── xpathi.py                # XPATH001 · Injeção XPath (CWE 643) · fluxo
│   │   ├── trustbound.py            # TRUST001 · Limite de confiança (CWE 501) · fluxo
│   │   ├── hash.py                  # HASH001 · Hash fraco (CWE 328) · padrão
│   │   ├── weakrand.py              # WEAKRAND001 · Aleatoriedade fraca (CWE 330) · padrão
│   │   ├── crypto.py                # CRYPTO001 · Criptografia fraca (CWE 327) · padrão
│   │   └── cookie.py                # COOKIE001 · Cookie sem Secure (CWE 614) · padrão
│   ├── scanner.py                   # coordena arquivos e regras, sem IA (CLI: python -m src.scanner)
│   ├── schemas.py                   # modelos Pydantic do relatório e da explicação
│   ├── relatorio.py                 # exportação: relatorio.json, relatorio.csv (completo) e achados.csv (triagem)
│   ├── entrada.py                   # entrada da interface: vários .java ou .zip, com nomes originais
│   ├── interpretador_ia.py          # pede à IA explicação e código corrigido (prompt v3; v1 na revisão) e valida a resposta
│   ├── correcao.py                  # aplica a correção da IA numa cópia do texto e gera o diff
│   ├── cache_ia.py                  # cache local das respostas da IA (F5 não gasta outra requisição)
│   ├── leitor_achados.py            # lê, filtra e grava o achados.csv (página Leitor de achados)
│   ├── llm.py                       # provedores de IA (Gemini padrão; `nenhum` desliga a IA)
│   ├── avaliador.py                 # TP/FP/TN/FN, métricas e cobertura contra o gabarito
│   ├── visualizacao.py              # leitura de resultados e avaliação humana para as páginas
│   └── config.py                    # carrega o .env
│
├── tests/                           # testes automatizados (pytest): um arquivo por regra, mais
│                                    #   scanner, parser (construções ocultas), relatório, entrada,
│                                    #   interpretador, avaliador, visualização e interface; contrato do
│                                    #   JSON (referencia/), provedores de IA e código corrigido
├── exemplos_dev/                    # exemplos Java próprios, rotulados à mão (desenvolvimento)
│   ├── 01_concatenado.java ... 06_malformado.java   # SQLI001
│   └── cmdi001/ cookie001/ crypto001/ hash001/ ldapi001/ path001/ trust001/ weakrand001/ xpath001/ xss/
├── demo/                            # casos da demonstração (fora dos testes e da avaliação)
│
├── tools/                           # scripts de avaliação e apoio
│   ├── piloto_benchmark.py          # sorteia amostra do Benchmark por CWE, roda o scanner e calcula métricas
│   ├── analise_erros.py             # por que cada caso ficou parcial (construções, origens indeterminadas)
│   ├── relatorio_avaliacao.py       # gera docs/relatorio_avaliacao.md a partir dos metricas.json
│   ├── revisao_ia.py                # sorteia achados, pede explicações à IA (prompt v1) e monta a planilha de revisão
│   ├── piloto_ia_v2.py              # piloto do código corrigido pela IA (prompt v2), numa única requisição
│   └── _issues3.py                  # script auxiliar usado para criar issues no GitHub
│
├── dados/
│   └── benchmark/                   # OWASP Benchmark Java (commit 1fa16b8), clonado à parte; fora do Git
│
├── resultados/                      # saídas registradas (nunca editadas à mão)
│   ├── 2026-11-03_<regra>_piloto/              # piloto de cada regra
│   ├── 2026-11-03_<regra>_avaliacao_final/     # avaliação final (relatorio.json/.csv, metricas.json, analise_erros.md)
│   ├── 2026-11-03_piloto_ia/                   # validação inicial da IA
│   ├── 2026-11-04_revisao_ia/                  # revisão da IA: interpretações, planilha e avaliacao_humana.csv
│   ├── 2026-11-12_weakrand001_avaliacao_final_parser_v2/  # WEAKRAND001 remedida após a correção do parser
│   └── tmp/                                    # saídas de teste (fora do Git)
│
└── docs/
    ├── documentacao.md / .pdf       # documentação resumida: como o projeto funciona e como executar
    ├── como_executar.md             # guia passo a passo (instalação, CLI, interface, IA, Benchmark)
    ├── limitacoes.md                # limitações: scanner, regras, IA (cota e prompt), avaliação e interface
    ├── pendencias.md                # o que falta fazer, decidir ou verificar (motor, JDK, IA, fases, texto)
    ├── relatorio_avaliacao.md       # tabela de piloto e avaliação final de todas as regras
    ├── contrato_<ID>.md             # contrato de cada uma das 11 regras, escrito antes do código
    ├── roadmap_vulnerabilidades.md  # planejamento das Fases A, B e C
    ├── decisoes.md                  # decisões e justificativas, por data (base do artigo do TCC 2)
    ├── decisoes/                    # diários longos: fases_a_b.md, xss.md, docker.md
    ├── progresso.md                 # registro de cada sessão de trabalho
    ├── demonstracao.md              # roteiro da apresentação
    ├── estrutura.md                 # plano original de pastas (20/10/2026; histórico)
    ├── Plano_de_Marcos_TCC1.pdf     # plano original
    └── Plano_de_Marcos_TCC1.1.md    # plano em vigor
```

`exemplos_dev/` (desenvolvimento) e `dados/benchmark/` (avaliação) ficam separados para que a avaliação não seja contaminada pelos ajustes das regras. Arquivos que nunca vão para o Git: `.env` (chave da API), `.venv/`, `dados/benchmark/BenchmarkJava/` e `resultados/tmp/`.

## Primeira regra: SQLI001

> Sinalizar **possível** SQL Injection quando, dentro de um único método, um valor vindo de uma **fonte externa reconhecida** alcança, por atribuição, cópia ou concatenação, a **string de consulta** passada a um **destino SQL reconhecido**.

| Elemento | Comportamento inicial |
|---|---|
| Fontes | `request.getParameter(...)`, `request.getHeader(...)`, `request.getCookies()` (lista a confirmar contra o Benchmark) |
| Destinos | `Statement.execute`, `executeQuery`, `executeUpdate`; `Connection.prepareStatement(sql)` quando `sql` já está contaminada |
| Propagação | Atribuição simples, cópia de variável, concatenação com `+` |
| Redefinição | Variável que recebe um novo valor perde a marca anterior |
| Não sinaliza | Consulta constante; valor passado por `setString(...)` e similares |
| Análise parcial | Chamada desconhecida, `if`, laço, fluxo vindo de outro método |

Exemplo contrastante:

```java
// Esperado: achado SQLI001
String id = request.getParameter("id");
String sql = "SELECT * FROM users WHERE id = '" + id + "'";
stmt.executeQuery(sql);

// Esperado: sem achado
String id = request.getParameter("id");
PreparedStatement ps = conn.prepareStatement("SELECT * FROM users WHERE id = ?");
ps.setString(1, id);
```

Contrato completo: `docs/contrato_SQLI001.md`. As demais regras seguem o mesmo modelo (`docs/contrato_<ID>.md`).

## Formato do relatório técnico

Exemplo gerado pelo scanner real com `exemplos_dev/01_concatenado.java` (`execucao_id` e data ajustados para o exemplo; o relatório completo também traz `limitacoes_gerais`):

```json
{
  "execucao_id": "20261103T140000",
  "iniciado_em": "2026-11-03T14:00:00-03:00",
  "versao_scanner": "0.1.0",
  "versoes_regras": [
    "SQLI001@0.1.0"
  ],
  "entrada": "exemplos_dev/01_concatenado.java",
  "arquivos": [
    {
      "arquivo": "exemplos_dev/01_concatenado.java",
      "hash_arquivo": "sha256:1f1dfcf440fc3bfdb2b9c4212406a24fad5e2bee4e39cd004f2e4ec593f880ee",
      "estado": "concluido",
      "regras_executadas": [
        "SQLI001@0.1.0"
      ],
      "achados": [
        {
          "id": "F-0001",
          "regra": "SQLI001",
          "cwe": 89,
          "metodo": "buscar",
          "linhas": [
            7,
            8,
            9
          ],
          "fonte": "request.getParameter(\"id\") (linha 7)",
          "destino": "stmt.executeQuery(sql) (linha 9)",
          "percurso": [
            "id <- request.getParameter(\"id\") (linha 7)",
            "sql <- \"SELECT * FROM users WHERE id = '\" + id + \"'\" (linha 8)"
          ],
          "evidencia": "stmt.executeQuery(sql)",
          "motivo": "Valor externo chega à consulta passada a um destino SQL."
        }
      ],
      "limitacoes": [],
      "erro": null
    }
  ],
  "cobertura": {
    "total": 1,
    "concluido": 1,
    "parcial": 0,
    "erro_parsing": 0,
    "nao_suportado": 0,
    "erro_interno": 0
  }
}
```

Estados possíveis por arquivo: `concluido`, `parcial`, `erro_parsing`, `nao_suportado`, `erro_interno`. **Um relatório sem achados e com estado `parcial` não significa código seguro.**

## Escopo e limites

**Dentro do escopo**

- SQL Injection (CWE 89) em um subconjunto documentado de Java (recorte original).
- As 10 regras adicionais das Fases A, B e C (ver [Regras implementadas](#regras-implementadas-e-resultados-no-benchmark)), **condicionadas à aprovação do orientador**.
- Fluxo linear dentro de um único método.
- Registro explícito de construções não suportadas e análise parcial.
- Interpretação por IA do relatório, preservando o original.

**Fora do escopo (TCC 1)**

- Contexto de saída no XSS (atributo, JavaScript, URL, CSS): a XSS001 trata só saída HTML genérica ([docs/decisoes/xss.md](docs/decisoes/xss.md)).
- Junção de ramos (`if/else`, `switch`, ternário) e propagação por coleções no motor de fluxo (issue #20).
- Fluxos entre métodos ou arquivos, laços e desvios arbitrários.
- Hotspots, complexidade, duplicação, esforço de correção.
- Correção automática, treinamento de modelo próprio.
- Comparação formal com outros scanners.
- Qualquer análise de logs de acesso, tráfego ou ataque.

O código analisado **nunca é executado**.

## Avaliação

Scanner e IA são avaliados **separadamente**.

**Scanner**, com o OWASP Benchmark Java (commit fixado, filtrado pelo CWE de cada regra):

- Piloto com cerca de 20 casos; a amostra final é definida depois de medir a cobertura.
- TP, FP, TN, FN, precisão, recall, F1 e taxa de falsos positivos, só nos casos com análise concluída.
- Cobertura sobre todos os casos planejados; parciais e falhas aparecem à parte, nunca contados como negativos.
- O gabarito é usado apenas pelo avaliador, nunca pelas regras.

**IA**, por revisão humana de cerca de 20 relatórios selecionados previamente:

- Critérios: fidelidade, correção técnica, informações inventadas e clareza (atende / parcialmente / não atende, com justificativa).
- Prompt, modelo, entrada, saída bruta, tempo e consumo registrados.
- **Estado (12/11/2026):** 20 casos sorteados (5 por regra de padrão) em `resultados/2026-11-04_revisao_ia/`; 15 explicações geradas com `gemini-3.5-flash`, 5 bloqueadas pela cota diária gratuita da API (o script `tools/revisao_ia.py` refaz só as que falharam). A classificação humana na `planilha_revisao.csv` **ainda não foi feita**.
- Métricas de detecção pertencem ao scanner, nunca à IA.

## Regras implementadas e resultados no Benchmark

Estado em 12/11/2026: 11 regras registradas (`REGRAS`), 146 testes passando. Avaliação por regra, amostra final disjunta do piloto, nenhuma regra ajustada olhando a amostra final.

| Regra | CWE | Tipo | Cobertura final | TP/FP/TN/FN (casos avaliados) | Observação |
|---|---|---|---|---|---|
| SQLI001 | 89 | fluxo | 2% (2/100) | 0/0/2/0 | nenhum vulnerável detectado |
| XSS001 | 79 | fluxo | 0% (0/100) | 0/0/0/0 | |
| CMDI001 | 78 | fluxo | 0% (0/100) | 0/0/0/0 | amostra refeita (semente 2027) após mudar a regra |
| PATH001 | 22 | fluxo | 0% | 0/0/0/0 | |
| LDAPI001 | 90 | fluxo | 0% (n=20 por classe) | 0/0/0/0 | |
| XPATH001 | 643 | fluxo | 0% (n=10 por classe) | 0/0/0/0 | |
| TRUST001 | 501 | fluxo | 0% (n=30 por classe) | 0/0/0/0 | |
| HASH001 | 328 | padrão | 72% | 36/0/36/0 | regra ajustada após o piloto (ver diário) |
| WEAKRAND001 | 330 | padrão | 91% (era 94%, ver ressalvas) | 50/0/41/0 | sinaliza qualquer `Random` |
| CRYPTO001 | 327 | padrão | 75% | 36/0/39/0 | |
| COOKIE001 | 614 | padrão (ausência) | 100% (40/40) | 20/0/20/0 | só 40 dos 67 casos medidos (pool seguro pequeno) |

**Como ler estes números (ressalvas):**
- Precisão e recall de 1,00 valem **só para os casos avaliados** (cobertura 72% a 100% nas regras de padrão), e o Benchmark é sintético; não indicam qualidade geral.
- O 0% das regras de fluxo vem do motor linear (valor externo nunca é reconhecido por causa de `if`, métodos auxiliares, ternários...), não da especificação dos destinos. A causa exata no Benchmark **não foi confirmada**, porque as regras não podem ser ajustadas olhando o código dele.
- Hipótese do roadmap ("regras de padrão cobrem mais que as de fluxo"): **sustentada nesta amostra e neste benchmark**.
- Critérios diferentes: CMDI001, PATH001, LDAPI001, XPATH001 e TRUST001 usam o critério restrito (construção não analisada só é limitação se esconde um destino da regra); SQLI001 e XSS001 usam o amplo. Os números **não são diretamente comparáveis** (issue aberta).
- **Correção do parser em 12/11/2026:** `return`, `throw` e atribuição a campo/array eram ignorados sem aviso (um destino como `return stmt.executeQuery(sql)` não gerava achado). A correção foi motivada por arquivos de teste do autor, não pelo Benchmark. A reexecução de todas as amostras já medidas só mudou a avaliação final da WEAKRAND001: 3 casos seguros passaram de concluído a parcial, e a cobertura caiu de 94% para 91%, na mesma amostra (`resultados/2026-11-12_weakrand001_avaliacao_final_parser_v2`). O resultado de 94% foi preservado como substituído.
- HASH001 e CMDI001 foram alteradas depois do piloto; o processo (e a nova amostra de CMDI001) está em `docs/decisoes/fases_a_b.md`.
- Resultados reproduzidos de forma independente pelo orquestrador (mesma amostra e mesmas contagens) para WEAKRAND001, HASH001, CRYPTO001, COOKIE001, SQLI001 e XSS001. As demais não foram reexecutadas.

Tabela completa (piloto e final de todas as regras): [docs/relatorio_avaliacao.md](docs/relatorio_avaliacao.md). Detalhes: [docs/limitacoes.md](docs/limitacoes.md), [docs/decisoes/fases_a_b.md](docs/decisoes/fases_a_b.md), [docs/decisoes/xss.md](docs/decisoes/xss.md).

## Como executar

Windows (em macOS ou Linux, use `python3` e `.venv/bin/python`):

```bash
py -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
```

**Requisitos e cuidados no Windows:**

- Python 3.14.0 (única versão testada; `requirements.txt` fixa todas as versões).
- **Clone perto da raiz** (ex.: `C:\tcc`). Em caminhos muito longos (~150 caracteres ou mais), o `pip install` pode falhar com `WinError 206` por causa do limite de 260 caracteres do Windows (alternativa: habilitar Long Paths).
- Se os acentos aparecerem quebrados no terminal, defina `PYTHONUTF8=1` (os arquivos gerados já são UTF-8).
- Saídas para teste devem ir em `resultados/tmp/` (ignorado pelo Git); exemplo: `--saida resultados/tmp/minha_execucao`.

```bash
# Só o scanner, sem IA e sem internet
.venv\Scripts\python.exe -m src.scanner exemplos_dev/ --saida resultados/tmp/minha_execucao

# Testes
.venv\Scripts\python.exe -m pytest

# Interface completa (scanner de um ou vários arquivos/.zip; no menu lateral, as páginas do OWASP Benchmark)
.venv\Scripts\streamlit.exe run app.py
```

**IA (opcional):** copie `.env.example` para `.env` e preencha `GEMINI_API_KEY` e `GEMINI_MODEL`. O `.env` nunca vai para o Git. Sem chave, o scanner e o relatório técnico funcionam normalmente. Para desligar a IA de propósito (código confidencial), use `LLM_PROVIDER=nenhum` (ver `docs/como_executar.md`, seção 5).

**Benchmark (avaliação):** `git clone https://github.com/OWASP-Benchmark/BenchmarkJava dados/benchmark/BenchmarkJava`, depois `git -C dados/benchmark/BenchmarkJava checkout 1fa16b84f77a438a7b7c929f0e67b947b0766861`. Avaliação: `.venv\Scripts\python.exe tools/piloto_benchmark.py --cwe 89 --regras SQLI001 --n 50 --semente 2026 --excluir resultados/2026-11-03_piloto/metricas.json --saida resultados/<pasta>` e `.venv\Scripts\python.exe tools/analise_erros.py resultados/<pasta> --cwe 89`.

## Visão futura

A interface deve permitir escolher o **tipo de revisão**:

- **Revisão dedicada:** o usuário escolhe uma ou mais vulnerabilidades (por exemplo, SQL Injection).
- **Revisão geral:** executa todas as regras registradas.

Para isso, o motor de fluxo de dados (`fluxo.py`) é genérico, e cada vulnerabilidade é uma **regra plugável** registrada em `src/regras/`. Uma nova vulnerabilidade (XSS, por exemplo) entra como uma regra nova, com suas fontes, destinos e proteções, sem reescrever o scanner.

```python
# src/regras/base.py  (esboço simplificado; a implementação real está no arquivo)
class Regra:
    id: str          # "SQLI001"
    cwe: int         # 89
    nome: str        # "SQL Injection"
    def analisar(self, metodo, fluxo) -> list[Achado]: ...

REGRAS = {"SQLI001": RegraSQLi(), "XSS001": RegraXSS(), ...}   # novas regras entram aqui

def escanear(arquivo, regras_escolhidas=None):
    regras = regras_escolhidas or REGRAS.keys()   # None = revisão geral
    ...
```

**O que entra no TCC 1 (implementado)**

- Estrutura de regras plugáveis, com as 11 regras registradas.
- Seletor de revisão na interface (dedicada ou geral), que lê `REGRAS`. A revisão geral informa quais regras foram executadas.
- O relatório registra quais regras foram executadas, porque "nenhum achado" só vale para o que foi verificado.
- Entradas aceitas: código Java e, opcionalmente, um relatório JSON já gerado pelo scanner, para ser reinterpretado pela IA sem reescanear.

**Trabalho futuro (TCC 2 ou depois)**

- As Fases A, B e C do [roadmap](docs/roadmap_vulnerabilidades.md) já foram implementadas no TCC 1.1. Ficam para o TCC 2: melhorar o motor de fluxo (junção de ramos, coleções, análise entre métodos), que é o que limita as regras de fluxo a 0% a 2% no Benchmark, e tratar o contexto de saída no XSS.
- Análise de logs de acesso ou tráfego de aplicações. É um problema diferente (detecção de ataques em tempo de execução), com técnicas, dados e avaliação próprios, e só entraria como objetivo separado.

## Plano e marcos

**Plano em vigor:** [docs/Plano_de_Marcos_TCC1.1.md](docs/Plano_de_Marcos_TCC1.1.md) (M7 a M12, novas vulnerabilidades). Os marcos do plano original abaixo foram todos concluídos antes das datas previstas.

O plano original está no documento **"Plano de Marcos do TCC 1"** (`docs/Plano_de_Marcos_TCC1.pdf`). Resumo:

| Marco | Período (2026) | Entrega | Horas |
|---|---|---|---|
| M1 | 20 a 26/10 | Fundação: estudo, repositório, contrato SQLI001, exemplos, escolha do parser | ~16 |
| M2 | 27/10 a 02/11 | Interface `Regra` plugável, primeira regra e propagação linear, com testes | ~20 |
| M3 | 03 a 09/11 | Scanner em lote sem IA, avaliador e piloto no Benchmark | ~20 |
| M4 | 10 a 16/11 | Interpretação dos relatórios por IA | ~14 |
| M5 | 17 a 23/11 | Interface e avaliações (scanner e IA) | ~16 |
| M6 | 24 a 30/11 | Análise de erros e documentação | ~10 |
| M7 | 01 a 07/12 | Instalação limpa e ensaio da apresentação | ~8 |
| M8 | 08 a 14/12 | Correções finais e pacote de entrega | ~8 |
| — | 15/12 | **Entrega do TCC 1** | — |

Total aproximado: 112 h. Se faltar tempo, reduzem-se as construções Java suportadas; a detecção própria nunca é substituída por detecção via IA.

## Princípios do projeto

1. **O scanner funciona sem IA.** Falha da API não impede o relatório técnico.
2. **A IA explica, não detecta.** Explicações ficam vinculadas a IDs existentes; IDs inventados são rejeitados.
3. **Incerteza é declarada.** Análise parcial nunca vira "seguro".
4. **Evidência antes de conclusão.** Cada achado liga fonte, percurso e destino com linhas do arquivo.
5. **Desenvolvimento e avaliação separados.** As regras não consultam rótulos nem IDs do Benchmark.
6. **Tudo versionado.** Parser, regras, scanner, dados, prompt e configuração ficam registrados.
7. **Nada é marcado como concluído sem evidência.** Teste executado, arquivo no repositório ou confirmação explícita.

## Referências

- [OWASP SQL Injection Prevention Cheat Sheet](https://cheatsheetseries.owasp.org/cheatsheets/SQL_Injection_Prevention_Cheat_Sheet.html)
- [OWASP Benchmark Java](https://github.com/OWASP-Benchmark/BenchmarkJava)
- [Streamlit: instalação](https://docs.streamlit.io/get-started/installation)
- [Gemini API: documentação](https://ai.google.dev/gemini-api/docs)
- [CWE-89: SQL Injection](https://cwe.mitre.org/data/definitions/89.html)

Versões e links devem ser reconferidos na documentação oficial no momento da implementação.
