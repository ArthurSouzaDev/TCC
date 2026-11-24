# Como executar o projeto (guia passo a passo)

> **Data:** 04/11/2026 (revisado após a revalidação da instalação limpa na `main`)
> **Estado verificado:** Windows 11, Python 3.14.0, Streamlit 1.66.1, `pytest` com **258 testes passando** (~13 s; atualizado em 18/11/2026). Comandos executados de verdade, a partir da raiz do repositório, com o `.venv` do projeto.
> **Regras registradas:** 11 (SQLI001, XSS001, HASH001, WEAKRAND001, CRYPTO001, COOKIE001, CMDI001, PATH001, LDAPI001, XPATH001, TRUST001). Este guia não assume uma lista fixa: veja a seção 1.4 para listar.
> **Não verificado neste guia:** (a) abrir a interface Streamlit em navegador e clicar nos botões (a descrição da seção 6 vem da leitura de `app.py`; o modo sem API é coberto por `tests/test_app.py`); (b) chamada real à IA (sem uso de chave); (c) instalação do zero em máquina limpa (isso foi validado em outra etapa, ver `docs/decisoes.md`, seção M7).

Este guia é para quem nunca viu o projeto (estudante, banca, orientador). Para entender **o que** o projeto é, leia o `README.md`; para entender **o que ele não consegue fazer**, leia `docs/limitacoes.md`.

Todos os comandos abaixo são executados na **raiz do repositório** (a pasta que contém `app.py`), no Windows. Usamos sempre `.venv\Scripts\python.exe`, para não depender do Python global.

---

## Sumário

1. [Pré-requisitos e instalação](#1-pré-requisitos-e-instalação)
2. [Rodar o scanner pela linha de comando](#2-rodar-o-scanner-pela-linha-de-comando)
3. [Como ler o relatório](#3-como-ler-o-relatório)
4. [Rodar os testes](#4-rodar-os-testes)
5. [Configurar a IA (opcional)](#5-configurar-a-ia-opcional)
6. [Interface Streamlit](#6-interface-streamlit)
7. [Avaliação no OWASP Benchmark](#7-avaliação-no-owasp-benchmark)
8. [Adicionar uma regra nova](#8-adicionar-uma-regra-nova)
9. [Solução de problemas](#9-solução-de-problemas)
10. [Glossário](#10-glossário)

---

> **Instalação limpa validada em 04/11/2026** (clone da `main` em pasta nova, Python 3.14.0, sem `.env`): venv + `pip install` ~1 min 30 s, scanner, 116 testes e Streamlit (endpoint de saúde) OK. Interface não aberta em navegador.

## 1. Pré-requisitos e instalação

### 1.1 O que você precisa

| Item | Detalhe |
|---|---|
| Sistema | Windows (testado no Windows 11). Em macOS/Linux troque `.venv\Scripts\python.exe` por `.venv/bin/python` e `py` por `python3` (não testado). |
| Python | **3.14.0** é a única versão testada. Confira com `py --version`. |
| Git | Só para clonar o repositório e o Benchmark. |
| Internet | Só para instalar dependências, clonar o Benchmark e usar a IA. O scanner roda **sem internet**. |
| Chave da API Gemini | **Opcional.** Sem ela tudo funciona, exceto a explicação por IA. |

### 1.2 Instalar

```powershell
# 1. Clone o repositório PERTO DA RAIZ do disco (ver aviso abaixo)
git clone https://github.com/ArthurSouzaDev/TCC C:\tcc
cd C:\tcc

# 2. Crie o ambiente virtual e instale as dependências (versões fixadas)
py -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
```

Dependências instaladas (todas com versão fixa em `requirements.txt`): `tree-sitter` e `tree-sitter-java` (leitura do código Java), `pydantic` (esquemas do relatório), `streamlit` (interface), `google-genai` (IA) e `pytest` (testes). A instalação leva alguns minutos.

### 1.3 Cuidados no Windows

1. **Caminho curto (erro `WinError 206`).** Se a pasta do projeto estiver em um caminho muito longo (cerca de 150 caracteres ou mais), o `pip install` pode falhar com `WinError 206`, por causa do limite de 260 caracteres do Windows. Solução: clone em algo como `C:\tcc` ou habilite "Long Paths" no Windows.
2. **Acentos quebrados no terminal.** Os arquivos gerados são UTF-8 corretos; o que quebra é a exibição no terminal (cp1252). Antes de rodar, defina:
   ```powershell
   $env:PYTHONUTF8 = "1"        # PowerShell (vale só para a janela atual)
   ```
   ```bash
   export PYTHONUTF8=1          # Git Bash
   ```
3. **Saídas de teste vão em `resultados/tmp/`.** Essa pasta é ignorada pelo Git, então você pode gerar relatórios à vontade sem sujar o repositório.

### 1.4 Conferir que está tudo certo

```powershell
.venv\Scripts\python.exe --version
.venv\Scripts\python.exe -c "from src.regras import REGRAS; print(list(REGRAS))"
```

Saída verificada em 04/11/2026: `Python 3.14.0` e `11` e a lista das 11 regras. O segundo comando é **a forma correta de saber quais regras existem** no momento; se mais regras forem adicionadas, elas aparecerão na lista.

---

## 2. Rodar o scanner pela linha de comando

O scanner é `python -m src.scanner ENTRADA [--saida PASTA] [--regras ID ...]`. Ele **não executa** o código Java (só lê), não usa IA e não precisa de internet.

### 2.1 Uma pasta inteira

```powershell
.venv\Scripts\python.exe -m src.scanner exemplos_dev/ --saida resultados/tmp/minha_execucao
```

Saída verificada:

```
62 arquivo(s): 41 concluído(s), 20 parcial(is), 1 erro(s) de parsing, 0 não suportado(s), 0 erro(s) interno(s); 26 achado(s)    <- exemplo (os números mudam se `exemplos_dev/` mudar)
relatórios em resultados\tmp\minha_execucao
```

A pasta de saída recebe `relatorio.json` (registro técnico), `relatorio.csv` (o mesmo relatório completo, em planilha) e `achados.csv` (tabela de triagem, uma linha por achado). Sem `--saida`, só o resumo é impresso.

### 2.2 Um arquivo só

```powershell
.venv\Scripts\python.exe -m src.scanner exemplos_dev/01_concatenado.java --saida resultados/tmp/um_arquivo
```

Saída: `1 arquivo(s): 1 concluído(s), ... 1 achado(s)`.

### 2.3 Escolher regras (revisão dedicada)

```powershell
.venv\Scripts\python.exe -m src.scanner exemplos_dev/ --regras SQLI001
```

Atenção: `exemplos_dev/` tem subpastas com exemplos de cada regra (`xss/`, `hash001/`...), e o scanner varre tudo recursivamente; por isso o total de arquivos é maior que os 6 exemplos básicos da tabela abaixo. Para só os básicos, passe um arquivo por vez.

Sem `--regras`, **todas** as regras registradas rodam (revisão geral). Um id inexistente (`--regras XXX`) termina com a mensagem `regras desconhecidas: ['XXX']` e código de saída 2. Uma entrada que não existe termina com a mensagem `entrada não encontrada: ...` e código de saída 2.

### 2.4 O que há em `exemplos_dev/` e `demo/`

| Arquivo | Estado esperado | Para que serve |
|---|---|---|
| `exemplos_dev/01_concatenado.java` | `concluido`, **1 achado** | Entrada externa concatenada na consulta (vulnerável) |
| `exemplos_dev/02_parametrizado.java` | `concluido`, sem achado | `PreparedStatement` com `setString` (seguro) |
| `exemplos_dev/03_constante.java` | `concluido`, sem achado | Consulta constante |
| `exemplos_dev/04_redefinido.java` | `concluido`, sem achado | Variável contaminada é sobrescrita antes do uso |
| `exemplos_dev/05_metodo_auxiliar.java` | `parcial`, sem achado | Consulta vem de método auxiliar: origem indeterminada |
| `exemplos_dev/06_malformado.java` | `erro_parsing` | Java com erro de sintaxe |
| `demo/nao_suportado_if.java` | `parcial`, sem achado | **Vulnerável de verdade**, mas tem `if` e por isso não é concluído |
| `demo/nao_suportado_interface.java` | `nao_suportado` | Interface, sem método com corpo |

`demo/` fica fora de `exemplos_dev/` de propósito: não entra nos testes nem na avaliação. Rode com `.venv\Scripts\python.exe -m src.scanner demo/` (resultado verificado: 0 concluídos, 1 parcial, 1 não suportado, 0 achados).

---

## 3. Como ler o relatório

### 3.1 Estados de cada arquivo

| Estado | Significa | Pode ser lido como "seguro"? |
|---|---|---|
| `concluido` | O arquivo foi analisado inteiro, dentro das construções suportadas. | Só em relação **às regras executadas** e ao que o scanner entende (ver 3.4). |
| `parcial` | Havia construções que o scanner não percorre (`if`, laços, `switch`, métodos auxiliares, ternário...). A análise é incompleta. | **Não.** |
| `erro_parsing` | O arquivo tem erro de sintaxe Java; não foi analisado. | **Não.** |
| `nao_suportado` | Nenhum método com corpo (ex.: interface). | **Não.** |
| `erro_interno` | Falha inesperada no scanner ao processar o arquivo (o lote continua; o erro fica registrado em `erro`). | **Não.** |

### 3.2 Campos do `relatorio.json`

Nível da execução: `execucao_id`, `iniciado_em`, `versao_scanner`, `versoes_regras` (quais regras rodaram, ex.: `SQLI001@0.1.0`), `entrada`, `arquivos`, `cobertura`, `limitacoes_gerais`.

Cada item de `arquivos`: `arquivo`, `hash_arquivo` (SHA-256, para provar qual versão do arquivo foi lida), `estado`, `regras_executadas`, `achados`, `limitacoes`, `erro`.

Cada **achado**:

| Campo | Significado | Exemplo (de `01_concatenado.java`) |
|---|---|---|
| `id` | Identificador único na execução (a IA só pode explicar IDs que existem) | `F-0001` |
| `regra`, `cwe` | Regra que disparou e o tipo de vulnerabilidade | `SQLI001`, `89` |
| `metodo` | Método Java onde ocorreu | `buscar` |
| `linhas` | Linhas envolvidas (fonte, propagação, destino) | `[7, 8, 9]` |
| `fonte` | De onde veio o valor externo | `request.getParameter("id") (linha 7)` |
| `percurso` | Como o valor chegou até a consulta | `id <- request.getParameter(...)`, `sql <- "..." + id + "..."` |
| `destino` | Chamada que executa a consulta | `stmt.executeQuery(sql) (linha 9)` |
| `evidencia` | Trecho do código | `stmt.executeQuery(sql)` |
| `motivo` | Explicação curta, escrita pela regra | "Valor externo chega à consulta passada a um destino SQL." |

Cada **limitação** (quando o estado é `parcial`): `regra`, `metodo`, `linha` e `motivo`. Exemplos reais: `construção 'if' não analisada` (linha 9 de `demo/nao_suportado_if.java`) e `origem da consulta em stmt.executeQuery(sql) não pôde ser determinada`.

### 3.3 Cobertura

O bloco `cobertura` conta quantos arquivos terminaram em cada estado (`total`, `concluido`, `parcial`, `erro_parsing`, `nao_suportado`, `erro_interno`). A cobertura de um lote é a fração de arquivos `concluido`. **Ela é tão importante quanto os achados**: cobertura baixa significa que o "nenhum achado" quase não vale nada.

### 3.4 Por que "sem achado" e "parcial" NÃO significam seguro

- **`demo/nao_suportado_if.java` é vulnerável de verdade** (o valor externo entra na consulta dentro de um `if`) e mesmo assim o relatório diz `parcial` e **zero achados**. O scanner declara que não conseguiu concluir; ele não afirma que está seguro.
- Mesmo `concluido` só vale para as regras listadas em `regras_executadas` e para as fontes e destinos conhecidos (lista fixa; frameworks como `JdbcTemplate` e JPA não são reconhecidos). Ver `docs/limitacoes.md`.
- No OWASP Benchmark (CWE 89), o recorte linear atual produziu **cobertura de 2%**: 98 de 100 casos ficaram `parcial` e nenhum dos 50 casos vulneráveis foi sinalizado. É um resultado negativo real, documentado em `docs/limitacoes.md` e `docs/decisoes.md`.

### 3.5 Os CSVs: planilhas para trabalhar no Excel

O `relatorio.json` é o registro técnico completo. Os CSVs servem para **agir** sobre o resultado. Usam separador `;` e UTF-8 com BOM, então o Excel em português abre com dois cliques, já em colunas e com acentos.

**`achados.csv`: planilha de triagem e correção** (uma linha por achado)

| Coluna | Para que serve |
|---|---|
| ID, Vulnerabilidade, Regra, CWE, Categoria OWASP Top 10 | Identificar o problema e agrupar/filtrar (ex.: todos os de "A03:2021 Injeção"). |
| Arquivo, Método, Linha, **Código na linha** | Achar o ponto exato no código sem abrir o arquivo. |
| Por que foi sinalizado, **Caminho do dado** | Entender a decisão do scanner. Nas regras de fluxo, o caminho mostra de onde veio o valor até onde chegou (ex.: `id recebe request.getParameter("id") (linha 7) → ...`). |
| **O que significa, Como corrigir, Referência** | Explicação em linguagem simples, correção recomendada e link (OWASP/CWE). Textos fixos por regra, em `src/regras/guia.py`, sem IA. |
| Explicação da IA | Preenchida só quando a planilha é baixada da interface depois de *Pedir explicação à IA*. |
| **Situação, Responsável, Observações** | Para acompanhar a correção. Situação começa como `a verificar`; sugestões: `confirmado`, `falso positivo`, `corrigido`. |

Uso típico: filtrar por Situação = `a verificar`, revisar cada linha, marcar `confirmado` ou `falso positivo`, atribuir um responsável e, depois da correção, marcar `corrigido` e rodar o scanner de novo.

**`relatorio.csv`: relatório completo em planilha** (o mesmo conteúdo do `relatorio.json`)

Dividido em seções, cada uma com título em maiúsculas e separada por uma linha em branco:

| Seção | Conteúdo |
|---|---|
| RESUMO DA EXECUÇÃO | ID e data da execução, versão do scanner, regras executadas (com versão), entrada, contagem por estado (completo, incompleto, erro de sintaxe, não suportado, erro interno), totais de achados e limitações e os avisos gerais. |
| ARQUIVOS | Por arquivo: **Resultado** em linguagem simples (ex.: "Análise incompleta (não garante que esteja seguro)"), estado técnico, achados, regras executadas, **o que não foi analisado**, erro e hash SHA-256. |
| ACHADOS | As mesmas colunas do `achados.csv` (todos os campos do JSON, mais o que significa e como corrigir). |
| LIMITAÇÕES | Uma linha por trecho não analisado: arquivo, linha, regra, método e motivo. |
| EXPLICAÇÃO DA IA | Só quando baixado da interface depois de *Pedir explicação à IA*: modelo, status, tempo, tentativas e IDs rejeitados. As explicações ficam na seção ACHADOS. |

Use o `relatorio.csv` para ler o resultado inteiro no Excel, e o `achados.csv` para filtrar e acompanhar as correções.

Os `relatorio.csv` das avaliações já gravadas em `resultados/2026-11-0*` usam o formato antigo e foram mantidos como estavam.

---|---|---|
| `achados.csv` | achado | `id, regra, nome_regra, cwe, arquivo, estado_arquivo, metodo, linhas, fonte, destino, percurso, evidencia, motivo` |
| `relatorio.csv` | arquivo | `arquivo, estado, regras_executadas, n_achados, achados` (ex.: `F-0001 SQLI001 (linha 9)`), `n_limitacoes, limitacoes` (linha, regra e motivo), `erro` |

Use o `achados.csv` para ler os problemas encontrados e o `relatorio.csv` para ver o que foi ou não analisado em cada arquivo. Os `relatorio.csv` das avaliações em `resultados/2026-11-0*` foram gerados com o formato antigo e foram mantidos como estavam.

---

## 4. Rodar os testes

```powershell
.venv\Scripts\python.exe -m pytest -q
```

Resultado em 18/11/2026: `258 passed` (~13 s; eram 117 em 04/11). Os testes não usam a internet nem chave de API (a IA é testada com um cliente falso). Os arquivos estão em `tests/` (`test_scanner.py`, `test_sqli.py`, `test_avaliador.py`, `test_interpretador.py`, `test_app.py`). Se novas regras forem adicionadas, o número de testes aumentará; os testes não dependem da quantidade de regras.

**Teste de contrato do JSON (desde 16/11/2026, issue #44):** `tests/test_contrato_json.py` impede que um campo existente do relatório seja removido ou renomeado (campos novos são permitidos, desde que opcionais), confere se todos os relatórios e interpretações gravados em `resultados/` continuam sendo lidos e compara o resultado do scanner em `exemplos_dev/` com a referência `tests/referencia/exemplos_dev.json`. Se uma mudança de regra alterar esse resultado **de propósito**, regenere a referência, confira o diff e explique o motivo no commit:

```powershell
$env:ATUALIZAR_REFERENCIA = "1"; .venv\Scripts\python.exe -m pytest tests/test_contrato_json.py; Remove-Item Env:ATUALIZAR_REFERENCIA
```

**Pandas fixado em 3.1.0 (16/11/2026):** com o pandas 3.1.1 (dependência do Streamlit), o **Smart App Control** do Windows bloqueava `pandas\_libs\_ujson.cp314-win_amd64.pyd` (evento 3077 do log *CodeIntegrity*, "não atende ao nível de assinatura"); a interface e os testes de interface quebravam com `DLL load failed while importing _ujson`. O arquivo da 3.1.0 carrega normalmente (o bloqueio é pela reputação do arquivo, não pela pasta), por isso `requirements.txt` fixa `pandas==3.1.0`. Se aparecer o mesmo erro em outra biblioteca, veja o log em Visualizador de Eventos → Microsoft → Windows → CodeIntegrity → Operational.

---

## 5. Configurar a IA (opcional)

**A IA só explica achados que o scanner já encontrou. Ela não detecta nada.** Sem ela o projeto é totalmente utilizável.

### 5.1 Passo a passo

1. Copie o modelo: `copy .env.example .env`
2. Edite o `.env`:
   ```
   GEMINI_API_KEY=sua_chave_aqui
   GEMINI_MODEL=nome_do_modelo
   GEMINI_MODEL_RESERVA=nome_do_modelo_reserva   # opcional
   ```
3. O `.env` está no `.gitignore`: **nunca** o envie ao Git nem o cole em relatórios.

**Provedor de IA (desde 16/11/2026, issue #45):** a variável `LLM_PROVIDER` escolhe de onde vem a resposta da IA. A lógica fica em `src/llm.py`.

| `LLM_PROVIDER` | Efeito |
|---|---|
| ausente ou `gemini` | Google Gemini, com `GEMINI_API_KEY` e `GEMINI_MODEL` (padrão, orientação do professor; mesmo comportamento de antes) |
| `vertex` | O mesmo Gemini pelo **Vertex AI (Google Cloud)**, usando os créditos do projeto do Google Cloud (#25). Não usa chave: veja o passo a passo abaixo. |
| `nenhum` | **IA desligada.** A interface não mostra o botão "Pedir explicação à IA" e nenhum código sai da máquina. Use com código confidencial. |
| outro nome | A interface avisa "LLM_PROVIDER desconhecido" e o relatório continua válido |

**Vertex AI com os créditos do Google Cloud (`LLM_PROVIDER=vertex`, desde 16/11/2026):**
1. Instale o Google Cloud CLI (`gcloud`) e, no projeto do Google Cloud que tem os créditos, ative a API **Vertex AI**.
2. Autentique uma vez: `gcloud auth application-default login`. O navegador abre; se pedir, cole o código de autorização (`4/0A...`) **no terminal do `gcloud`**, nunca num arquivo do projeto. O Google grava as credenciais em `%APPDATA%\gcloud\application_default_credentials.json`, fora do repositório.
3. No `.env`: `LLM_PROVIDER=vertex`, `GOOGLE_CLOUD_PROJECT=<id do projeto>`, `GOOGLE_CLOUD_LOCATION=global` e `GEMINI_MODEL=gemini-3.5-flash`.
4. Teste com uma requisição: `.venv\Scripts\python.exe tools/piloto_ia_v2.py --saida resultados/tmp/teste_vertex`.

O código de autorização vale uma vez e por poucos minutos; ele não é uma chave de API e não funciona em `GEMINI_API_KEY`.

Outros provedores (Claude, modelo local) podem ser acrescentados em `src/llm.py` sem mudar o interpretador nem a interface; nenhum foi implementado ainda. `tools/revisao_ia.py` usa sempre o Gemini, para não misturar modelos na revisão da IA.

Modelos (desde 19/11/2026): **principal `GEMINI_MODEL=gemini-3.5-flash-lite`** e **reserva `GEMINI_MODEL_RESERVA=gemini-3.1-flash-lite`**. Se o principal falhar (sobrecarga 503, cota 429, prazo 504 ou resposta fora do formato), o mesmo pedido vai na hora para a reserva, sem as esperas de 10 s e 30 s; a interface avisa, e a interpretação grava o modelo que respondeu (`modelo`) e o erro do principal (`falha_modelo_principal`). Cada modelo tem o seu cache. Deixar `GEMINI_MODEL_RESERVA` vazio desliga a reserva. As 15 explicações da revisão da IA (#15) foram geradas com o `gemini-3.5-flash` (decisão de 12/11/2026); `tools/revisao_ia.py` não usa reserva, para não misturar modelos. O `gemini-3.8-flash` respondeu 503 nas três tentativas feitas em 03/11/2026.

A chave precisa ser de um projeto/conta com acesso à API; uma chave de projeto "free" sem permissão gerou 403 durante o desenvolvimento.

### 5.2 Erros comuns

| Erro | Causa provável | O que fazer |
|---|---|---|
| `RuntimeError: defina GEMINI_API_KEY e GEMINI_MODEL no .env` (verificado) | Variáveis ausentes ou vazias | Criar/preencher o `.env` na raiz do projeto. A interface mostra isso como aviso; o relatório continua válido. |
| `403 PERMISSION_DENIED` ("free tier is not available for this project") | A chave pertence a um projeto sem acesso (ex.: conta free incorreta) | Usar chave de outro projeto/conta com acesso. Trocar de modelo **não** resolve. |
| `429 RESOURCE_EXHAUSTED` (`...PerMinute...FreeTier` ou `...PerDay...FreeTier`) | Chave na camada gratuita: 5 requisições por minuto e 20 por dia | Esperar o tempo indicado em `retryDelay` (por minuto) ou o dia seguinte (por dia). O interpretador não repete chamadas em 429 para não gastar cota. Para mais volume, ativar billing no projeto da chave. |
| `402 RESOURCE_EXHAUSTED` ("Your prepayment credits are depleted") (verificado em 16/11/2026) | Os créditos pré-pagos do projeto da chave acabaram | Recarregar ou gerenciar o billing em AI Studio (`ai.studio/projects`). Trocar de modelo não resolve. O relatório continua válido. |
| `504 DEADLINE_EXCEEDED` ("Deadline expired before operation could complete") (verificado em 16/11/2026) | A resposta passou do prazo. Com prazo de 30 s, o v2 sempre estourava; com schema estruturado, o modelo travou até 180 s | Desde 16/11 o prazo padrão é 180 s (`LLM_TIMEOUT_S`) e o v2 não envia schema. Se ainda ocorrer, aumente `LLM_TIMEOUT_S` ou analise menos arquivos por vez. Não há nova tentativa automática em 504. |
| `503 UNAVAILABLE` ("high demand") (verificado em 18/11/2026) | Servidor do Google sobrecarregado (transitório). **Não depende do tamanho do arquivo:** em 18/11 até um pedido mínimo recebeu 503 ou 504 em `gemini-3.5-flash`, `gemini-3.5-flash-lite`, `gemini-3.8-flash` e `gemini-flash-latest` | Desde 18/11 o interpretador espera 10 s e 30 s e tenta de novo (até 2 vezes a mais); se continuar, a interface mostra "o Gemini está sobrecarregado". Tentar de novo em alguns minutos; na demonstração, usar o cache ou "Abrir relatório salvo". |
| `400 INVALID_ARGUMENT` | Requisição recusada pela API (ocorreu quando o schema Pydantic era enviado; já corrigido com `SCHEMA_GEMINI`) | Se reaparecer após mexer em `src/interpretador_ia.py`, verifique o schema enviado. |
| Status `falha` na interpretação | Timeout, cota, rede ou resposta fora do formato (2 tentativas, 1 s de espera; em 503, mais 2 com 10 s e 30 s) | O relatório técnico **não é afetado**; tente de novo mais tarde. |
| Explicação com `rejeitadas` | A IA citou ID inexistente/duplicado ou deixou um achado sem explicação | É o comportamento esperado de proteção; o ID inventado é descartado. |

Na interface, quando não há achado, o botão "Pedir explicação" fica desabilitado (a IA não tem o que explicar).

### 5.3 Código corrigido pela IA (prompt v2; v3 desde 19/11/2026)

Desde 16/11/2026 (issue #46), a explicação pedida na interface usa o **prompt v2**: para cada achado, a IA recebe o trecho do código e devolve a explicação, uma correção resumida e o **código corrigido**. No cartão do achado aparece o diff (linhas removidas com `-`, novas com `+`); na planilha `achados.csv`, a coluna "Código corrigido pela IA (não verificado)". O código **não é compilado nem verificado**: revise antes de usar (ver `limitacoes.md`, 4.4).

Desde 19/11/2026 o padrão é o **prompt v3**: além do v2, exige código que compile no Java 17 só com a API padrão (sem bibliotecas externas nem classes inexistentes), verificação de `null` nas entradas, validações que falham fechadas e a lista de `imports`; cada regra envia uma diretriz própria. Os imports entram no diff e na coluna "Imports necessários (IA)" do CSV; quando o código usa um pacote fora da plataforma Java (ex.: `org.owasp.encoder`), aparece um aviso. Correções de referência e o piloto real: [`correcoes_referencia.md`](correcoes_referencia.md).

Piloto com a IA real, numa única requisição (6 exemplos: SQLI, CMDI, XSS, HASH, CRYPTO e COOKIE):

```powershell
.venv\Scripts\python.exe tools/piloto_ia_v2.py --saida resultados/AAAA-MM-DD_piloto_ia_v2
```

Grava `relatorio.json`, `interpretacao.json` (prompt, resposta bruta, tempo) e `resumo.md`, que tem uma tabela por achado e o diff de cada correção. Para cada correção, o scanner roda de novo numa cópia em memória; "achado sumiu" é **indicativo** (sem compilar). `tools/revisao_ia.py` continua usando o prompt v1.

**Verificado em 16/11/2026:** piloto real com `gemini-3.5-flash`, 6 achados em 83,7 s, todos com código corrigido; resultado em `resultados/2026-11-16_piloto_ia_v2/resumo.md`. O v2 é lento: na interface, "Pedir explicação à IA" pode levar 1 a 2 minutos. O prazo máximo de cada chamada é `LLM_TIMEOUT_S` no `.env` (padrão 180 s).

**Verificado em 12/11/2026:** chamadas reais com `gemini-3.5-flash` via `tools/revisao_ia.py` (15 de 20 com sucesso; falhas por 429 e 503, tratadas sem afetar os relatórios). O histórico das tentativas reais está em `docs/decisoes.md` e um exemplo de resposta gravada em `resultados/2026-11-03_piloto_ia/interpretacao_gemini-3.5-flash.json`.

---

## 6. Interface Streamlit

```powershell
.venv\Scripts\streamlit.exe run app.py --browser.gatherUsageStats false
```

O navegador abre em `http://localhost:8501`. Para encerrar, `Ctrl+C` no terminal. A interface carrega o `.env` sozinha, se existir.

> Nota: a descrição abaixo vem da leitura de `app.py`. Nesta tarefa a interface **não foi aberta em navegador** (e o teste de subida do servidor não pôde ser repetido). O modo sem API é coberto por `tests/test_app.py`, e a subida do servidor foi validada na instalação limpa (M7).

### 6.1 Cada controle, de cima para baixo

| Controle | O que faz |
|---|---|
| **1. Código: Exemplos / Colar código / Enviar arquivos** | Escolhe a origem. *Exemplos* permite escolher **um ou vários** arquivos de `exemplos_dev/` (inclusive as subpastas de cada regra); *Colar* abre uma caixa de texto; *Enviar arquivos* aceita **vários `.java` de uma vez ou um `.zip` com o projeto** (do zip só os `.java` são lidos, mantendo as pastas; limite de 500 arquivos e 20 MB). Tudo é analisado numa execução só, com IDs de achado únicos. *Ver código* mostra cada arquivo com números de linha. |
| **2. Regras** | Dois quadros: *regras de fluxo* e *regras de padrão*, uma caixa de seleção por regra (nome, ID e CWE; passe o mouse no `?` para a descrição). Atalhos: *Todas*, *Só fluxo*, *Só padrão*, *Nenhuma*. Abaixo aparece se é **revisão geral** (todas) ou **dedicada** (quais). |
| **Executar scanner** | Roda a análise (desabilitado sem código ou sem regra; com vários arquivos, o botão diz quantos). Mostra arquivos, quantos foram analisados por completo, achados, limitações e regras executadas. Com vários arquivos, o seletor **Mostrar** filtra as abas por arquivo e cada achado indica o arquivo. Os relatórios usam o nome original de cada arquivo. Se não houver achado e a análise for parcial, aparece o aviso de que isso **não** indica código seguro. |
| **Pedir explicação à IA** | Envia o relatório à IA; a explicação aparece em azul dentro de cada achado. Sem chave, mostra um aviso e o relatório segue válido. |
| **Aba Achados** | Um cartão por achado: regra, linhas, motivo, fonte/destino e percurso (regras de fluxo) ou local (regras de padrão), e o trecho do código com `►` nas linhas do achado. |
| **Aba Tabela** | Prévia da tabela de achados (código, como corrigir, situação) e dos arquivos analisados. |
| **Aba Limitações** | Trechos que o scanner não conseguiu analisar (linha, regra, motivo). |
| **Aba JSON** | O relatório técnico completo, navegável (setas abrem e fecham cada parte). |
| **Relatório completo (CSV) / Relatório completo (JSON) / Só achados, para triagem (CSV)** | O CSV completo tem tudo o que está no JSON, em seções; o de triagem é uma tabela simples de achados (ver 3.5). Os três incluem a explicação e o código corrigido da IA, se ela foi pedida. No JSON, ficam no campo `interpretacao_ia` (desde 16/11/2026, #55; antes havia um botão "Explicação JSON" separado). |
| **Abrir relatório salvo** (origem, no passo 1) | Lista as execuções **salvas automaticamente** e também aceita um `relatorio.json` baixado da interface. Mostra os achados, a explicação da IA e o diff do código corrigido **sem nova requisição**, e permite baixar os CSVs de novo. Relatórios gravados antes de 18/11/2026 não têm o código-fonte: neles o trecho e o diff não aparecem, só o código corrigido. |
| **O que corrigir** | No `relatorio.json` exportado pela interface, a seção `plano_de_correcao` vem **no topo**: um item por achado com arquivo, linha, código atual, o que fazer, código corrigido pela IA (e as linhas que ele substitui), explicação e de onde veio a sugestão (IA, não verificada, ou orientação fixa da regra). No `achados.csv`, as colunas de correção vêm logo depois do código: ID, Vulnerabilidade, Arquivo, Linha, Código na linha, Por que foi sinalizado, Correção sugerida pela IA, Código corrigido pela IA, Explicação da IA, Como corrigir, Situação…; os detalhes técnicos ficam no fim. |
| **Gravação automática** | Cada vez que a explicação da IA é gerada (sem falha), a interface grava `resultados/execucoes/<execucao_id>/` com `relatorio.json` (relatório, IA e código-fonte, campo `codigos_fonte`), `relatorio.csv` e `achados.csv`. Pedir a explicação de novo na mesma execução substitui a gravação. A pasta contém o código analisado e fica **fora do Git**; para mudar o lugar, use `EXECUCOES_DIR` no `.env`. |

**Recarregar a página (F5) apaga o resultado da tela.** Para não gastar outra requisição: (a) escolha a execução em "Abrir relatório salvo" (gravada automaticamente) ou reabra lá o **Relatório completo (JSON)** baixado; ou (b) analise o mesmo código de novo e peça a explicação: a resposta é reaproveitada do **cache local** (`resultados/tmp/cache_ia/`, fora do Git) quando o código, as regras e o modelo são os mesmos. Para limpar o cache, apague a pasta; para mudar o lugar, use `LLM_CACHE_DIR` no `.env`.

### 6.2 Roteiro rápido para testar

1. Escolha *Exemplo* → `01_concatenado.java` → *Executar scanner*: deve mostrar `F-0001`.
   Clique em *Só padrão* e execute de novo: nenhum achado (o exemplo é de SQL Injection).
2. Troque para `05_metodo_auxiliar.java`: aparece o aviso de parcial.
3. Com `.env` configurado, volte ao `01` e clique em *Pedir explicação*.

### 6.3 Página "Benchmark - Revisão da IA" (menu lateral)

> As duas páginas **Benchmark** do menu lateral tratam da **avaliação do scanner no OWASP Benchmark** (o conjunto público de casos de teste em Java usado no TCC). Elas **não** mostram o código analisado na página principal. Cada uma traz esse aviso no topo.

Os casos são achados do scanner em arquivos do Benchmark, explicados pela IA; aqui se avalia a qualidade das explicações.

Para fazer a revisão humana das explicações (M11) sem alternar entre Excel, JSON e código.

| Elemento | O que faz |
|---|---|
| **Contadores e barra** | Achados na planilha, quantos têm explicação da IA e quantos já foram avaliados nos 4 critérios. |
| **Mostrar só os que faltam avaliar** | Esconde os achados já avaliados. |
| **◀ Anterior / lista / Próximo ▶** | Navega pelos achados. ✅ = avaliado, ⬜ = falta, ⚠️ sem IA = a explicação falhou (não há o que avaliar). |
| **Código analisado** | Trecho do arquivo do Benchmark em volta do achado; `►` marca as linhas do achado. *Arquivo completo* mostra o arquivo inteiro. Exige o Benchmark em `dados/benchmark/BenchmarkJava` (seção 7.1). |
| **Achado do scanner / Explicação da IA** | Evidência e motivo do scanner, ao lado da explicação e da correção sugerida pela IA, mais a verificação automática (que não substitui a revisão). |
| **Sua avaliação** | Fidelidade, correção técnica, sem informações inventadas e clareza (atende / parcialmente / não atende), justificativa e revisor. *Salvar avaliação* grava em `resultados/2026-11-04_revisao_ia/avaliacao_humana.csv`. |
| **Resumo das avaliações** | Contagem por critério e nível, só dos achados com os 4 critérios preenchidos. |

O `avaliacao_humana.csv` **não é apagado** quando `tools/revisao_ia.py` roda de novo (a `planilha_revisao.csv`, sim). Se você já tinha preenchido a planilha no Excel, a página aproveita esses valores; o que for salvo pela página tem prioridade.

### 6.4 Página "Benchmark - Resultados" (menu lateral)

Lê os `metricas.json` e `analise_erros.md` de `resultados/` (não roda nada). Mostra a faixa de cobertura das regras de padrão e de fluxo, um gráfico de cobertura na avaliação final por regra, a tabela completa com filtros (regras, fase, versões descartadas) e o `analise_erros.md` da execução escolhida.

---

### 6.5 Página "Leitor de achados" (menu lateral)

Abre a planilha de triagem `achados.csv` de uma **execução salva** (lista de `resultados/execucoes/`) ou de um arquivo enviado (também um que já foi aberto e salvo no Excel). Não roda o scanner nem a IA.

| Parte | O que faz |
|---|---|
| **1. Qual análise revisar** | A análise salva mais recente abre sozinha; dá para escolher outra ou enviar um `achados.csv`. |
| **Visão geral** | Problemas encontrados, quantos já foram revisados (com barra de progresso), quantos têm correção da IA e arquivos afetados. |
| **2. Filtros** | Tipo de problema, arquivo, situação, busca de texto e "Mostrar só os que faltam revisar". |
| **Aba Um a um** | Um problema por vez (◀ ▶): o que foi encontrado, por que é um risco, **código atual ao lado da correção sugerida pela IA** (ou da orientação fixa, sem IA), explicação da IA e, recolhidos, os detalhes técnicos (regra, CWE, OWASP, caminho do dado). Embaixo, a decisão: Situação (🟡 a verificar, 🔴 confirmado, ⚪ falso positivo, 🟢 corrigido, 🔵 risco aceito), Responsável e Observações; *Salvar e ir para o próximo* agiliza a triagem. |
| **Aba Lista completa** | Tabela só de leitura com a situação de cada problema. |
| **Aba Resumo em gráficos** | Problemas por tipo e por situação. |
| **Guardar** | Em análises salvas, cada decisão é gravada na hora no `achados.csv` da execução (o `relatorio.json` não muda). Em planilha enviada, as decisões ficam na sessão: use *Baixar planilha com a triagem*. |

## 7. Avaliação no OWASP Benchmark

A avaliação mede o scanner contra o gabarito do Benchmark. O gabarito é lido **apenas** pelo avaliador (`src/avaliador.py`), nunca pelas regras.

### 7.1 Obter o Benchmark no commit fixado

```powershell
git clone https://github.com/OWASP-Benchmark/BenchmarkJava dados/benchmark/BenchmarkJava
git -C dados/benchmark/BenchmarkJava checkout 1fa16b84f77a438a7b7c929f0e67b947b0766861
```

São cerca de 5.700 arquivos; a pasta `dados/benchmark/` é ignorada pelo Git. O clone existente foi conferido: `git -C dados/benchmark/BenchmarkJava rev-parse HEAD` devolve exatamente `1fa16b84f77a438a7b7c929f0e67b947b0766861`. (O clone em si, partindo do zero, **não** foi refeito neste guia.)

### 7.2 Rodar o piloto/avaliação

```powershell
.venv\Scripts\python.exe tools/piloto_benchmark.py --cwe 89 --regras SQLI001 --n 5 --semente 7 --excluir resultados/2026-11-03_piloto/metricas.json --saida resultados/tmp/meu_piloto
```

| Opção | Significado |
|---|---|
| `--cwe` | CWE do gabarito a avaliar (padrão 89). |
| `--regras` | **Obrigatório.** Ids das regras que rodam (só elas). Use o ID da regra correspondente à CWE (liste com o comando da seção 1.4). |
| `--n` | Casos **por classe**: `--n 5` sorteia 5 vulneráveis + 5 seguros = 10 arquivos. |
| `--semente` | Semente do sorteio; mesma semente = mesma amostra (reprodutível). |
| `--excluir` | `metricas.json` de uma execução anterior cuja amostra deve ser evitada, tornando a nova amostra **disjunta** (importante para não avaliar nos mesmos casos usados antes). |
| `--benchmark` | Pasta do Benchmark (padrão `dados/benchmark/BenchmarkJava`). |
| `--saida` | **Obrigatório.** Pasta de saída. |

Saída verificada (execução acima): 10 arquivos, todos `parcial`, `TP=FP=TN=FN=0`, `cobertura 0.0`. Isso é coerente com o resultado documentado do projeto (cobertura muito baixa). Gera em `--saida`: `relatorio.json`, `relatorio.csv` e `metricas.json`. A amostra copiada para análise fica em `resultados/tmp/amostra_cwe<CWE>` (ignorada pelo Git).

> Aviso (verificado): o comando de avaliação do `README.md` (`--n 50 --semente 2026 --excluir ... --saida ...`) **falha hoje** com `error: the following arguments are required: --regras`, porque `--regras` passou a ser obrigatório. Use o comando acima, acrescentando `--regras SQLI001`. A avaliação final registrada usou `--n 50 --semente 2026` excluindo o piloto de `semente 42`.

### 7.3 Análise de erros

```powershell
.venv\Scripts\python.exe tools/analise_erros.py resultados/tmp/meu_piloto
```

Lê o `relatorio.json` da pasta e grava `analise_erros.md` lá mesmo (também imprime na tela), com: estado por classe real (vulnerável/seguro), quantos arquivos foram afetados por cada limitação (`if`, `for`, `while`, `switch`, "origem da consulta indeterminada em destino X") e a primeira limitação de cada arquivo. Aceita `--cwe` e `--benchmark`. Sem argumento, mostra o uso. **Isso responde "por que a cobertura é baixa".**

### 7.4 Como interpretar `metricas.json`

| Campo | Significado |
|---|---|
| `TP` | Verdadeiro positivo: achado em caso realmente vulnerável. |
| `FP` | Falso positivo: achado em caso seguro. |
| `TN` | Verdadeiro negativo: análise **concluída** sem achado em caso seguro. |
| `FN` | Falso negativo: análise **concluída** sem achado em caso vulnerável. |
| `avaliados` | `TP+FP+TN+FN`. |
| `total_planejado` | Todos os casos sorteados. |
| `precisao` | `TP / (TP+FP)`: dos alertas, quantos eram reais. |
| `recall` | `TP / (TP+FN)`: dos vulneráveis, quantos foram achados. |
| `f1` | Média harmônica de precisão e recall. |
| `taxa_fp` | `FP / (FP+TN)`. |
| `cobertura` | `avaliados / total_planejado`. |

Regras de contagem (`docs/decisoes.md`):

- Achado presente → positivo previsto (mesmo em arquivo `parcial`).
- Sem achado e `concluido` → negativo previsto.
- Sem achado e `parcial`/erro/não suportado → **não avaliado**: entra só na cobertura, nunca vira "negativo".

`null` em precisão/recall/F1 quer dizer **indefinido** (divisão por zero, por exemplo, quando não houve nenhum positivo previsto). Não é erro: significa que não há dados para a métrica. **Sempre leia as métricas junto com a cobertura.**

---

## 8. Adicionar uma regra nova

Resumo (a documentação completa está no código e nos documentos citados):

1. Leia a interface em `src/regras/base.py`: uma regra herda de `Regra`, define `id`, `cwe`, `nome`, `versao`, opcionalmente `fonte(expr)` e implementa `analisar(metodo, fluxo)`, devolvendo `ResultadoRegra` (achados e limitações). Use `registrar(...)` para entrar em `REGRAS`.
2. Use `src/regras/sqli.py` (SQLI001) como modelo: listas de fontes e destinos e verificação do primeiro argumento da chamada.
3. Registre o módulo novo em `src/regras/__init__.py` (hoje ele importa `sqli`; a nova regra precisa ser importada ali para aparecer em `REGRAS`).
4. Escreva exemplos rotulados e testes em `tests/`; não consulte rótulos do Benchmark dentro da regra.
5. Avalie com `tools/piloto_benchmark.py --cwe <CWE> --regras <ID>` em amostra **disjunta** de qualquer amostra usada para desenvolver a regra.
6. O plano das próximas vulnerabilidades (CWEs, fases A/B/C, tipo de regra) está em `docs/roadmap_vulnerabilidades.md`.

Verifique o registro com o comando da seção 1.4.

---

## 9. Solução de problemas

| Sintoma | Causa | Solução |
|---|---|---|
| `pip install` falha com `WinError 206` | Caminho do projeto longo demais (limite de 260 caracteres) | Clonar em `C:\tcc` ou habilitar Long Paths |
| Acentos quebrados no terminal | Terminal em cp1252 | `PYTHONUTF8=1` (os arquivos gerados já são UTF-8) |
| `python` não encontrado / pacotes não importam | Está usando o Python global | Usar sempre `.venv\Scripts\python.exe` |
| `ModuleNotFoundError: src` | Comando rodado fora da raiz | `cd` para a raiz do repositório (onde está `app.py`) |
| `entrada não encontrada: ...` | Caminho digitado errado | Conferir o caminho do `.java` ou da pasta |
| `regras desconhecidas: [...]` (saída 2) | ID de regra inexistente em `--regras` | Listar com o comando da seção 1.4 |
| `piloto_benchmark.py: error: ... --regras` | `--regras` é obrigatório | Passar `--regras <ID>` (e `--saida`) |
| Piloto falha por falta do Benchmark | Clone ausente ou em outra pasta | Seção 7.1, ou usar `--benchmark` |
| `relatorio.json não encontrado em ...` (`analise_erros.py`) | Pasta errada | Passar a pasta `--saida` do piloto |
| Tudo `parcial`, sem achados | Limitação do recorte (fluxo linear) | Normal no Benchmark; veja `analise_erros.md`. **Não é "seguro".** |
| IA: erro 403, 503, 400 ou "defina GEMINI_API_KEY" | Ver seção 5.2 | Ver seção 5.2 |
| Streamlit não abre | Porta ocupada ou servidor não iniciou | Rodar `streamlit run app.py --server.port 8502`; use a linha de comando (seção 2) como alternativa |
| Resultados aparecem como arquivos novos no Git | Saída fora de `resultados/tmp/` | Usar `--saida resultados/tmp/...` |

---

## 10. Glossário

| Termo | Significado |
|---|---|
| **SQL Injection (CWE 89)** | Valor controlado pelo usuário vai parar, sem tratamento, dentro de uma consulta SQL. |
| **Análise estática** | Examina o código sem executá-lo. |
| **AST** | Árvore sintática do código, produzida pelo `tree-sitter`. |
| **Fonte** | Onde um dado externo entra (ex.: `request.getParameter`). |
| **Destino (sink)** | Onde o dado é perigoso (ex.: `executeQuery`). |
| **Fluxo de dados** | O caminho do valor da fonte ao destino. |
| **Regra** | Lógica que decide se um fluxo é um achado (ex.: `SQLI001`). |
| **Achado** | Possível vulnerabilidade apontada pelo scanner, com evidência. |
| **Estado** | Situação da análise de um arquivo (`concluido`, `parcial`, ...). |
| **Cobertura** | Fração dos casos que o scanner conseguiu concluir. |
| **OWASP Benchmark** | Projeto de teste com casos Java rotulados (vulnerável/seguro) e gabarito. |
| **Gabarito** | Arquivo `expectedresults-1.2.csv` com o rótulo real de cada caso. |
| **TP / FP / TN / FN** | Verdadeiro/falso positivo/negativo. |
| **Precisão / Recall / F1** | Qualidade dos alertas / dos achados reais encontrados / média harmônica. |
| **Amostra disjunta** | Amostra sem nenhum caso em comum com outra, para não contaminar a avaliação. |
| **IA (Gemini)** | Modelo que apenas explica achados já existentes; não detecta. |
| **venv** | Ambiente virtual Python (`.venv`) com as dependências do projeto. |
