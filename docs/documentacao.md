# Scanner de vulnerabilidades Java com interpretação por IA

**Documentação do projeto: como funciona e como executar**

Projeto de TCC 1 de Arthur Souza · Versão de 24/11/2026 · Entrega prevista: 15/12/2026

---

## 1. O que é o projeto

Um **scanner estático próprio**, escrito em Python, que lê código Java (sem executá-lo) e aponta **possíveis vulnerabilidades**. O resultado é um relatório técnico estruturado (JSON e planilhas CSV). Uma **IA** (Google Gemini) lê esse relatório e explica cada achado em linguagem simples, sugerindo uma correção de código.

Três ideias guiam o projeto:

1. **O scanner funciona sem IA.** Toda a detecção é feita por regras escritas no projeto. Se a IA falhar ou estiver desligada, o relatório continua completo e válido.
2. **A IA explica, não detecta.** Ela só comenta achados que o scanner já encontrou. Respostas com IDs inventados são descartadas.
3. **Incerteza é declarada.** Quando o scanner não consegue analisar um trecho, ele registra uma *limitação*. "Nenhum achado" numa análise parcial **não** significa código seguro.

**O que o projeto não é:** não é WAF, IDS ou detector de ataques em tempo real; não analisa tráfego nem logs de acesso; não corrige código sozinho (a correção da IA é uma sugestão para uma pessoa revisar); não substitui ferramentas profissionais de análise estática.

---

## 2. Como funciona

### 2.1 Visão geral

```
 Código Java          Scanner próprio             Relatório técnico         Camada de IA            Interface
 (nunca executado) -> parser + fluxo + regras ->  JSON / CSV de achados  -> explica e sugere    ->  resultado, explicação,
                      (sem IA)                    ("os logs")               correção (opcional)     diff e planilhas
```

O caminho de um arquivo Java tem quatro etapas.

**Etapa 1. Entrada.** O código chega por uma de três portas, todas usando o mesmo scanner:

| Porta | Como |
|---|---|
| Linha de comando | `python -m src.scanner <arquivo ou pasta>` |
| Interface web (Streamlit) | exemplos prontos, código colado, vários `.java` ou um `.zip` de projeto |
| Avaliação no OWASP Benchmark | `tools/piloto_benchmark.py` sorteia uma amostra de casos de teste |

**Etapa 2. Análise (sem IA).** Para cada arquivo:

| Módulo | O que faz |
|---|---|
| `src/parser_java.py` | Usa a biblioteca *tree-sitter* para transformar o texto Java numa árvore sintática e extrair métodos, instruções e números de linha. |
| `src/fluxo.py` | Acompanha, dentro de um método, de onde vem o valor de cada variável: **externa** (veio do usuário, por exemplo `request.getParameter`), **conhecida** (constante) ou **desconhecida**. |
| `src/regras/` | Cada regra decide se há achado, limitação ou nada. São 11 regras plugáveis (seção 3). |
| `src/scanner.py` | Coordena arquivos e regras e numera os achados (`F-0001`, `F-0002`...), únicos na execução. |

**Etapa 3. Saídas.** `src/relatorio.py` grava:

| Arquivo | Para quê |
|---|---|
| `relatorio.json` | Registro técnico completo: achados, limitações, cobertura, versões das regras. É o que a IA lê. |
| `relatorio.csv` | O mesmo conteúdo em planilha, dividido em seções (resumo, arquivos, achados, limitações, IA). |
| `achados.csv` | Planilha de triagem: um achado por linha, com código da linha, como corrigir, correção da IA e colunas para acompanhar (Situação, Responsável, Observações). |

Os CSVs usam separador `;` e UTF-8 com BOM, para abrir direto no Excel em português.

**Etapa 4. Uso do relatório.**

- **IA** (`src/interpretador_ia.py`, via `src/llm.py`): recebe os achados e o trecho do código de cada um e devolve explicação, correção resumida e **código corrigido** (não verificado). A resposta é validada: IDs inexistentes são rejeitados e o código só é aceito se o intervalo de linhas fizer sentido.
- **Interface** (`app.py` e `pages/`): mostra o resultado, a explicação, o *diff* da correção e os botões de download.
- **Avaliação** (`src/avaliador.py`): compara os achados com o gabarito do OWASP Benchmark (verdadeiros/falsos positivos e negativos).

### 2.2 Regras de fluxo e regras de padrão

- **Regras de fluxo** seguem o dado da entrada do usuário (fonte) até um ponto perigoso (destino), passando por atribuições e concatenações. Exemplo de SQL Injection:

```java
String id = request.getParameter("id");                     // fonte: entrada do usuário
String sql = "SELECT * FROM users WHERE id = '" + id + "'";  // o dado contamina a consulta
stmt.executeQuery(sql);                                      // destino: achado SQLI001
```

  O motor de fluxo é **linear e dentro de um método só**: `if`, laços, ternários e métodos auxiliares tornam a análise *parcial*.

- **Regras de padrão** procuram o uso de uma API insegura, sem depender do caminho do dado. Exemplo: `MessageDigest.getInstance("MD5")` gera um achado HASH001.

### 2.3 Estado de cada arquivo

| Estado | Significado |
|---|---|
| `concluido` | Analisado por completo pelas regras executadas. |
| `parcial` | Algum trecho não pôde ser analisado (ver *limitações*). **Não garante segurança.** |
| `erro_parsing` | O arquivo tem erro de sintaxe Java. |
| `nao_suportado` | Construção que o scanner não trata (ex.: interface sem métodos com corpo). |
| `erro_interno` | Falha do próprio scanner naquele arquivo. |

### 2.4 Anatomia de um achado

Cada achado no `relatorio.json` traz: `id`, `regra`, `cwe`, `metodo`, `linhas`, `fonte`, `destino`, `percurso` (os passos do dado), `evidencia` e `motivo`. Exemplo real (`exemplos_dev/01_concatenado.java`):

```json
{
  "id": "F-0001", "regra": "SQLI001", "cwe": 89, "metodo": "buscar", "linhas": [7, 8, 9],
  "fonte": "request.getParameter(\"id\") (linha 7)",
  "destino": "stmt.executeQuery(sql) (linha 9)",
  "percurso": ["id <- request.getParameter(\"id\") (linha 7)",
               "sql <- \"SELECT * FROM users WHERE id = '\" + id + \"'\" (linha 8)"],
  "evidencia": "stmt.executeQuery(sql)",
  "motivo": "Valor externo chega à consulta passada a um destino SQL."
}
```

Quando exportado pela interface, o JSON também leva, em campos opcionais: `plano_de_correcao` (no topo: o que corrigir em cada achado), `interpretacao_ia` (explicação, código corrigido, modelo, prompt e resposta bruta) e `codigos_fonte` (o código analisado, para reabrir com o diff).

### 2.5 A camada de IA

| Aspecto | Como funciona |
|---|---|
| Provedor | `LLM_PROVIDER` no `.env`: `gemini` (padrão, com chave do Google AI Studio), `vertex` (Google Cloud) ou `nenhum` (IA desligada: nada sai da máquina). |
| Modelos | Principal `gemini-3.5-flash-lite`; reserva `gemini-3.1-flash-lite`, usada na hora se o principal falhar (sobrecarga, cota, prazo ou resposta inválida). |
| Prompt | **v3** (padrão): pede código que compile no Java 17 só com a API padrão, verificação de `null`, validações que falham fechadas e a lista de `imports`. Cada regra envia uma diretriz própria. O v1 (só explicação) é mantido para a revisão humana já feita. |
| O que é enviado | Os achados e um trecho de código em volta de cada um (5 linhas antes e depois), não o projeto inteiro. |
| Validação | IDs inventados ou duplicados são rejeitados; código fora do trecho enviado é descartado; a explicação continua. |
| Falhas | Nova tentativa com espera em sobrecarga (503); sem repetição em cota (429) ou prazo (504). O relatório técnico nunca é afetado. |
| Cache | Mesma pergunta ao mesmo modelo reaproveita a resposta de `resultados/tmp/cache_ia/` (não gasta requisição). |
| Gravação automática | Toda explicação gerada na interface é salva em `resultados/execucoes/<execucao_id>/` (JSON com o código-fonte e os dois CSVs), para consultar depois. |

**O código corrigido pela IA não é compilado nem testado.** O scanner pode reanalisá-lo (indicativo), mas a decisão é sempre de uma pessoa.

---

## 3. Regras implementadas

| Regra | Vulnerabilidade | CWE | Tipo |
|---|---|---|---|
| SQLI001 | SQL Injection | 89 | fluxo |
| XSS001 | Cross-Site Scripting (refletido) | 79 | fluxo |
| CMDI001 | Injeção de comando | 78 | fluxo |
| PATH001 | Path traversal | 22 | fluxo |
| LDAPI001 | Injeção LDAP | 90 | fluxo |
| XPATH001 | Injeção XPath | 643 | fluxo |
| TRUST001 | Violação de limite de confiança | 501 | fluxo |
| HASH001 | Hash fraco | 328 | padrão |
| WEAKRAND001 | Aleatoriedade fraca | 330 | padrão |
| CRYPTO001 | Criptografia fraca | 327 | padrão |
| COOKIE001 | Cookie sem `Secure` | 614 | padrão |

Cada regra tem um contrato escrito antes do código (`docs/contrato_<ID>.md`) e um texto fixo de "o que significa" e "como corrigir" (`src/regras/guia.py`), usado mesmo sem IA.

**Resultado no OWASP Benchmark** (amostra final, separada da usada no desenvolvimento): as regras de padrão analisam de 72% a 100% dos casos, sem erros nos casos analisados; as regras de fluxo analisam de 0% a 2%, por causa do motor linear. Detalhes em `docs/relatorio_avaliacao.md` e `docs/limitacoes.md`.

---

## 4. Como executar

Todos os comandos são executados na **raiz do repositório** (a pasta que contém `app.py`), no Windows, com o Python do ambiente virtual (`.venv\Scripts\python.exe`). Em macOS/Linux, use `python3` e `.venv/bin/python` (não testado).

### 4.1 Pré-requisitos

| Item | Detalhe |
|---|---|
| Sistema | Windows 11 (testado) |
| Python | **3.14.0** (única versão testada) |
| Git | Para clonar o repositório e o Benchmark |
| Internet | Só para instalar, clonar o Benchmark e usar a IA. O scanner funciona offline. |
| Chave da API Gemini | Opcional. Sem ela, tudo funciona menos a explicação por IA. |

### 4.2 Instalação

```powershell
# 1. Clone perto da raiz do disco (caminhos longos causam WinError 206 no pip)
git clone https://github.com/ArthurSouzaDev/TCC C:\tcc
cd C:\tcc

# 2. Ambiente virtual e dependências (versões fixadas em requirements.txt)
py -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt

# 3. Conferir: deve listar as 11 regras
.venv\Scripts\python.exe -c "from src.regras import REGRAS; print(list(REGRAS))"
```

Dependências principais: `tree-sitter` e `tree-sitter-java` (leitura do Java), `pydantic` (formato do relatório), `streamlit` (interface), `google-genai` (IA), `pandas` 3.1.0 e `pytest` (testes).

Se os acentos aparecerem quebrados no terminal, rode antes `$env:PYTHONUTF8 = "1"` (os arquivos gerados já são UTF-8).

### 4.3 Configurar a IA (opcional)

```powershell
copy .env.example .env
```

Edite o `.env`:

```
LLM_PROVIDER=gemini
GEMINI_API_KEY=sua_chave_aqui
GEMINI_MODEL=gemini-3.5-flash-lite
GEMINI_MODEL_RESERVA=gemini-3.1-flash-lite
LLM_TIMEOUT_S=180
```

| Variável | Uso |
|---|---|
| `LLM_PROVIDER` | `gemini`, `vertex` ou `nenhum` (desliga a IA; use com código confidencial) |
| `GEMINI_API_KEY` | Chave do Google AI Studio (só para `gemini`) |
| `GEMINI_MODEL` / `GEMINI_MODEL_RESERVA` | Modelo principal e reserva (reserva vazia = sem reserva) |
| `LLM_TIMEOUT_S` | Prazo de cada chamada, em segundos (padrão 180) |
| `GOOGLE_CLOUD_PROJECT` / `GOOGLE_CLOUD_LOCATION` | Só para `vertex` (autenticar antes com `gcloud auth application-default login`) |
| `EXECUCOES_DIR` / `LLM_CACHE_DIR` | Trocam as pastas da gravação automática e do cache |

O `.env` está no `.gitignore`: **nunca** o envie ao Git.

### 4.4 Usar pela linha de comando

```powershell
# Uma pasta inteira (todas as regras)
.venv\Scripts\python.exe -m src.scanner exemplos_dev/ --saida resultados/tmp/minha_execucao

# Um arquivo
.venv\Scripts\python.exe -m src.scanner exemplos_dev/01_concatenado.java --saida resultados/tmp/um_arquivo

# Só algumas regras (revisão dedicada)
.venv\Scripts\python.exe -m src.scanner exemplos_dev/ --regras SQLI001 XSS001
```

O terminal mostra um resumo (arquivos por estado e número de achados). A pasta de `--saida` recebe `relatorio.json`, `relatorio.csv` e `achados.csv`. Use `resultados/tmp/` para testes: ela fica fora do Git. A linha de comando não usa IA.

### 4.5 Usar pela interface web

```powershell
.venv\Scripts\streamlit.exe run app.py --browser.gatherUsageStats false
```

O navegador abre em `http://localhost:8501`. Para encerrar, `Ctrl+C` no terminal.

**Página principal (scanner)**

1. **Código:** escolha *Exemplos*, *Colar código*, *Enviar arquivos* (vários `.java` ou um `.zip`) ou *Abrir relatório salvo*.
2. **Regras:** marque as regras (atalhos *Todas*, *Só fluxo*, *Só padrão*). Todas = revisão geral; algumas = revisão dedicada.
3. **Executar scanner:** mostra arquivos, estado, achados e limitações, em abas (*Achados*, *Tabela*, *Limitações*, *JSON*). Cada achado aparece num cartão com motivo, percurso do dado e trecho do código.
4. **Pedir explicação à IA** (se configurada): a explicação aparece em cada achado, com o *diff* da correção sugerida. A execução é salva automaticamente.
5. **Exportar:** *Relatório completo (CSV)*, *Relatório completo (JSON)* e *Só achados, para triagem (CSV)*.

Recarregar a página (F5) limpa a tela. Para não gastar outra requisição, abra a execução em *Abrir relatório salvo*: ela volta com a explicação, o código e o *diff*.

**Página "Leitor de achados"** (menu lateral): abre o `achados.csv` de uma análise salva (a mais recente abre sozinha) ou um arquivo enviado e guia a triagem:

- visão geral com total de problemas, quantos já foram revisados (barra de progresso) e quantos têm correção da IA;
- filtros por tipo de problema, arquivo, situação e busca de texto;
- aba **Um a um**: o que foi encontrado, por que é um risco, **código atual ao lado da correção sugerida**, explicação da IA e detalhes técnicos recolhidos; embaixo, a decisão (*a verificar*, *confirmado*, *falso positivo*, *corrigido*, *risco aceito*), responsável e observações, com *Salvar e ir para o próximo*;
- abas **Lista completa** e **Resumo em gráficos**.

Em análises salvas, cada decisão é gravada na hora no `achados.csv` da execução; numa planilha enviada, use *Baixar planilha com a triagem*.

**Páginas "Benchmark"** (menu lateral; tratam da avaliação do scanner, não do código da página principal):

- **Revisão da IA:** revisão humana de 20 explicações da IA sobre casos do Benchmark, em quatro critérios (fidelidade, correção técnica, sem informação inventada, clareza). Grava em `resultados/2026-11-04_revisao_ia/avaliacao_humana.csv`. Precisa do Benchmark clonado (seção 4.7).
- **Resultados:** cobertura, precisão, recall e F1 de cada regra, com gráfico, filtros e a análise de erros de cada execução.

### 4.6 Roteiro rápido de demonstração

1. *Exemplos* → `01_concatenado.java` → *Executar scanner*: aparece o achado `F-0001` (SQL Injection).
2. Clique em *Só padrão* e execute de novo: nenhum achado (o exemplo é de SQL Injection, regra de fluxo).
3. Troque para `05_metodo_auxiliar.java`: análise **parcial**, com o aviso de que isso não indica código seguro.
4. Volte ao `01`, marque *Todas* e clique em *Pedir explicação à IA*: explicação e *diff* da correção.
5. Abra o **Leitor de achados**: a análise aparece pronta para triagem.

Na banca, se a IA estiver lenta ou sobrecarregada, use *Abrir relatório salvo* com uma execução gravada antes.

### 4.7 Avaliação no OWASP Benchmark

```powershell
# Obter o Benchmark no commit usado em todas as medições (fora do Git)
git clone https://github.com/OWASP-Benchmark/BenchmarkJava dados/benchmark/BenchmarkJava
git -C dados/benchmark/BenchmarkJava checkout 1fa16b84f77a438a7b7c929f0e67b947b0766861

# Rodar uma amostra: CWE, regra, tamanho, semente e amostras a excluir
.venv\Scripts\python.exe tools/piloto_benchmark.py --cwe 89 --regras SQLI001 --n 5 --semente 7 `
    --excluir resultados/2026-11-03_piloto/metricas.json --saida resultados/tmp/meu_piloto

# Explicar por que os casos ficaram parciais
.venv\Scripts\python.exe tools/analise_erros.py resultados/tmp/meu_piloto --cwe 89
```

Saídas: `relatorio.json`, `relatorio.csv`, `metricas.json` e `analise_erros.md`. O gabarito é lido **só** pelo avaliador, nunca pelas regras. Métricas valem apenas para os casos com análise concluída; parciais entram só na cobertura.

### 4.8 Testes automatizados

```powershell
.venv\Scripts\python.exe -m pytest -q
```

Resultado em 24/11/2026: **317 testes passando** (cerca de 26 s). Os testes não usam internet nem chave de API: a IA é simulada por um cliente falso. Há testes por regra, do scanner, do relatório, da interface e um **teste de contrato** que impede remover ou renomear campos do JSON.

---

## 5. Estrutura do repositório

```
TCC/
  app.py                  interface: página principal do scanner
  pages/                  Benchmark - Revisão da IA, Benchmark - Resultados, Leitor de achados
  src/
    parser_java.py        leitura do Java (tree-sitter)
    fluxo.py              motor de fluxo de dados (linear, dentro de um método)
    regras/               uma regra por vulnerabilidade + guia.py (textos de correção)
    scanner.py            coordena arquivos e regras (linha de comando)
    schemas.py            formato do relatório (Pydantic)
    relatorio.py          exportação JSON/CSV e gravação automática
    entrada.py            entrada da interface (.java, .zip, relatório salvo)
    interpretador_ia.py   prompt, chamada e validação da resposta da IA
    llm.py                provedores de IA (gemini, vertex, nenhum)
    correcao.py           aplica a correção numa cópia e gera o diff
    cache_ia.py           cache local das respostas da IA
    leitor_achados.py     leitura e triagem do achados.csv
    avaliador.py          métricas contra o gabarito do Benchmark
  tests/                  testes (pytest)
  exemplos_dev/           exemplos Java rotulados (desenvolvimento)
  demo/                   casos da demonstração
  tools/                  scripts de avaliação (Benchmark, revisão da IA, pilotos)
  dados/benchmark/        OWASP Benchmark (clonado à parte; fora do Git)
  resultados/             saídas registradas; tmp/ e execucoes/ ficam fora do Git
  docs/                   guias, contratos das regras, decisões, limitações, pendências
```

Nunca vão para o Git: `.env`, `.venv/`, `dados/benchmark/BenchmarkJava/`, `resultados/tmp/` e `resultados/execucoes/` (esta guarda o código analisado).

---

## 6. Limitações principais

- **Fluxo linear num método só:** `if/else`, laços, ternários, coleções e chamadas a outros métodos ou classes tornam a análise parcial. É a causa da cobertura de 0% a 2% das regras de fluxo no Benchmark.
- **Sem análise de tipos:** destinos são reconhecidos pelo nome do método; pode haver falso positivo em métodos homônimos e falso negativo em APIs fora da lista (ex.: `JdbcTemplate`, JPA).
- **XSS sem contexto de saída:** trata só saída HTML genérica.
- **Correção da IA não verificada:** não é compilada (a máquina de desenvolvimento só tem o JRE 8, sem `javac`).
- **Cota da IA:** a chave gratuita permite 20 requisições por dia e 5 por minuto; um pedido leva de 1 a 2 minutos.
- **Benchmark sintético:** precisão e recall valem só para os casos avaliados e não indicam qualidade geral.

Lista completa em `docs/limitacoes.md`; o que falta fazer em `docs/pendencias.md`.

---

## 7. Problemas comuns

| Sintoma | Causa | O que fazer |
|---|---|---|
| `WinError 206` no `pip install` | Caminho da pasta muito longo | Clonar em `C:\tcc` ou habilitar *Long Paths* |
| Acentos quebrados no terminal | Terminal em cp1252 | `$env:PYTHONUTF8 = "1"` |
| `DLL load failed while importing _ujson` | *Smart App Control* do Windows bloqueia uma DLL do pandas 3.1.1 | Manter `pandas==3.1.0` (já fixado) |
| "defina GEMINI_API_KEY" | `.env` ausente ou vazio | Seção 4.3; o relatório continua válido |
| `429 RESOURCE_EXHAUSTED` | Cota da chave esgotada | Esperar (minuto ou dia seguinte) |
| `503 UNAVAILABLE` / `504` | Sobrecarga ou demora do Google | Tentar em alguns minutos; a reserva entra sozinha; usar *Abrir relatório salvo* |
| Tudo `parcial`, sem achados | Limitação do motor linear | Normal no Benchmark; ver `analise_erros.md`. **Não é "seguro".** |
| `ImportError` na interface depois de atualizar o código | O servidor guardou a versão antiga de um módulo | Encerrar (`Ctrl+C`) e rodar o Streamlit de novo |
| Página Benchmark sem código | Benchmark não clonado | Seção 4.7 |

---

## 8. Para aprofundar

| Documento | Conteúdo |
|---|---|
| `README.md` | Visão completa, arquitetura detalhada, formato do relatório, resultados por regra |
| `docs/como_executar.md` | Guia passo a passo com saídas verificadas e todos os erros conhecidos |
| `docs/limitacoes.md` | Limitações do scanner, das regras, da IA e da avaliação |
| `docs/contrato_<ID>.md` | Contrato de cada regra (fontes, destinos, o que sinaliza e o que não sinaliza) |
| `docs/relatorio_avaliacao.md` | Tabela de piloto e avaliação final de todas as regras |
| `docs/correcoes_referencia.md` | Correções de referência e diretrizes do prompt v3 |
| `docs/decisoes.md` | Decisões e justificativas, por data |
| `docs/pendencias.md` | O que falta fazer, decidir ou verificar |
