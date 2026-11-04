# Diário das Fases A e B (regras além de SQLI001)

Escrito durante a execução, sem omitir resultados ruins. O orquestrador integra o que for necessário a `docs/decisoes.md`, `docs/limitacoes.md` e `README.md` (este arquivo não os edita).

## Pendências e condições (03/11/2026)

- **Aprovação do orientador para ampliar o escopo: NÃO existe.** Segundo `docs/Plano_de_Marcos_TCC1.1.md`, M8 a M11 dependem dela (prazo 10/11). Todo o trabalho abaixo é feito sob essa condição; nada aqui afirma aprovação.
- Regra de processo cumprida: contratos escritos antes do código, a partir de documentação Java/OWASP/CWE; **nenhum arquivo `.java` do Benchmark foi aberto ou lido**. O Benchmark foi tocado só por `tools/piloto_benchmark.py`, `tools/analise_erros.py` e pelo gabarito via avaliador.
- Ambiente: a worktree do agente nasceu de um `main` antigo (sem `src/regras`, tools, tests). Foi movida (`git reset --hard`) para a branch `ArthurSouzaDev/staghorn` (commit 529f0f9), que contém o trabalho real do projeto. Nenhum commit anterior foi reescrito.

## Mudanças de infraestrutura (compartilhadas)

Todas retrocompatíveis; `src/fluxo.py` e `src/regras/base.py` **não foram alterados**.

1. `src/parser_java.py` (aditivo):
   - `new X(args)` passou a ser convertido em `Expr("chamada", nome="new X", receptor=None, args=...)` (antes era `outro`, ignorado). Assim o motor de fluxo existente registra a criação de objeto como chamada observada, sem mexer em `fluxo.py`. Necessário para `new Random()`, `new Cookie(...)`, `new File(...)`, `new ProcessBuilder(...)`. A SQLI001 não é afetada (nenhum destino dela tem esse nome; `x = new Y()` continua desconhecido).
   - `Instrucao` ganhou `texto` e `chamadas` (opcionais, só em `controle`): código da construção e **todas as chamadas dentro de if/for/while/switch/catch/finally...**, sem fluxo de dados. Motivo: o parser original descarta o corpo dessas construções, e regras de padrão (argumento literal) não precisam de fluxo para ver `MessageDigest.getInstance("MD5")` dentro de um `if`/`catch`.
2. `src/regras/comum.py` (novo): fontes web compartilhadas, `RegraFluxo` (base fonte->destino, mesmo comportamento da SQLI001), `chamadas_visiveis`, `resolver_literal`, `achado_padrao`.
3. `tests/test_interpretador.py`: `relatorio()` passou a usar `analisar_pasta(EX, ["SQLI001"])`. Motivo: o teste varre `exemplos_dev/` recursivamente com todas as regras e esperava exatamente os achados da SQLI001; as novas pastas `exemplos_dev/<id>/` quebrariam a contagem. Se outro agente editar a mesma linha, a resolução é manter o filtro `["SQLI001"]`.
4. `src/regras/__init__.py`: uma linha de import por regra.

## HASH001 (CWE 328, categoria hash)

**Data: 03/11/2026.** Contrato: `docs/contrato_HASH001.md`. Código: `src/regras/hash.py`. Exemplos: `exemplos_dev/hash001/` (7). Testes: `tests/test_hash.py`.

### Decisões
- Algoritmos fracos: MD2, MD4, MD5, SHA-1, SHA1 e SHA (alias Java de SHA-1), segundo a lista de nomes padrão de algoritmos do Java e CWE-328. Complemento `DigestUtils.md5Hex` etc.
- Argumento resolvido só se literal, ou variável cuja última atribuição é literal e que nenhuma construção opaca escreve; senão limitação (`parcial`), nunca "seguro".
- Propósito do hash (senha x checksum) não é distinguido: MD5/SHA-1 é sempre sinalizado. Possível FP, declarado.

### Tentativas e erros (em ordem)
1. **Versão 1** (aplicava a regra só ao trecho linear + limitação sempre que um `if/catch` mencionava `MessageDigest`/`DigestUtils`). Piloto (n=10 por classe, semente 42, `resultados/2026-11-03_hash001_piloto_v1`): TP 6, FP 0, TN 0, FN 0, **cobertura 30%** (17 de 20 arquivos parciais; **todos os 10 seguros ficaram parciais**, logo TN = 0). Causa lida em `analise_erros.py`: 11 arquivos tinham limitação por `catch`, 6 por algoritmo indeterminado, 2 por `if`.
2. **Versão 1b**: limitação só se a construção contém a chamada (`MessageDigest.getInstance(`), não só o nome da classe. Resultado idêntico (30%). Hipótese de "apenas citar o nome em texto" refutada; os `catch` contêm chamadas de fato.
3. **Versão 2** (atual): chamadas dentro de construções passam a ser vistas sem fluxo (extensão do parser descrita acima). Motivo registrado: esta é a hipótese do roadmap ("regras de padrão não dependem de atravessar if/catch"), que só se realiza se o parser expuser essas chamadas. **Esta alteração foi motivada pelo resultado do piloto** (cobertura e TN = 0), não por leitura de código do Benchmark; o piloto é a amostra de desenvolvimento e continua sendo reportado como tal.

### Resultados (Benchmark, CWE 328: 236 casos, 129 vulneráveis, 107 seguros)
| Execução | Regra | n por classe | TP | FP | TN | FN | Avaliados/planejados | Cobertura | Precisão | Recall |
|---|---|---|---|---|---|---|---|---|---|---|
| piloto v1 (semente 42) | v1 | 10 | 6 | 0 | 0 | 0 | 6/20 | 30% | 1,00 | 1,00 |
| piloto v2 (semente 42) | v2 | 10 | 7 | 0 | 7 | 0 | 14/20 | 70% | 1,00 | 1,00 |
| **avaliação final** (semente 2026, disjunta do piloto) | v2 | 50 | 36 | 0 | 36 | 0 | 72/100 | **72%** | 1,00 | 1,00 |

Os 28 arquivos não avaliados (14 vulneráveis, 14 seguros) são todos `parcial` por uma única causa: **algoritmo em `getInstance` não é literal nem variável com literal** (`analise_erros.py`: "indeterminada em destino: getInstance", 28). O rótulo do relatório diz "consulta" por ser texto da ferramenta feita para SQLI. A causa de fundo não foi investigada lendo o Benchmark (proibido); fica como limitação: o valor vem de fora do método (chamada/campo/configuração).

### Limitações
Ver contrato. Em especial: propósito do hash não distinguido; origem do algoritmo fora do método vira `parcial`; código fora de `method_declaration` não é visto; precisão 1,00 e recall 1,00 valem **só para os 72% avaliados** em amostra de 100 casos de um único benchmark sintético.

## WEAKRAND001 (CWE 330, categoria weakrand)

**Data: 03/11/2026.** Contrato: `docs/contrato_WEAKRAND001.md`. Código: `src/regras/weakrand.py`. Exemplos: `exemplos_dev/weakrand001/` (5). Testes: `tests/test_weakrand.py` (9).

### Decisões
- Sinaliza no **ponto de criação** do gerador: `new Random`, `new SplittableRandom`, `Math.random()`, `ThreadLocalRandom.current()` (base: Javadoc de `java.util.Random`: não é criptograficamente seguro). `SecureRandom` e `UUID.randomUUID()` não sinalizam.
- Uso (`nextInt`, `nextBytes`...) em receptor de origem desconhecida (parâmetro, campo, retorno de outro método) vira limitação (`parcial`), nunca "seguro". Efeito colateral aceito: `Scanner.nextInt()` com receptor desconhecido também gera limitação.
- **O contexto (valor sensível ou não) não é distinguido**: qualquer `Random` é sinalizado. Possível FP em código real, assumido; o Benchmark não mede isso.

### Tentativas
Uma versão só. A regra **não foi ajustada** após o piloto.

### Resultados (Benchmark, CWE 330: 493 casos, 218 vulneráveis, 275 seguros)
| Execução | n por classe | TP | FP | TN | FN | Avaliados/planejados | Cobertura | Precisão | Recall |
|---|---|---|---|---|---|---|---|---|---|
| piloto (semente 42) | 10 | 10 | 0 | 9 | 0 | 19/20 | 95% | 1,00 | 1,00 |
| **avaliação final** (semente 2026, disjunta) | 50 | 50 | 0 | 44 | 0 | 94/100 | **94%** | 1,00 | 1,00 |

Casos não avaliados na final: 6, todos seguros e parciais, todos pela mesma limitação: `nextBytes` em receptor de origem desconhecida. Não investiguei o motivo lendo o Benchmark (proibido). Hipótese a testar em trabalho futuro: gerador obtido por outra fábrica documentada de `SecureRandom` (ex.: `getInstanceStrong()`); **não** foi implementado para não ajustar a regra olhando a amostra.

### Limitações
Contexto de uso não distinguido; geradores em campos/inicializadores/construtores não são vistos; sem análise de tipos. Métricas perfeitas (precisão e recall 1,00 nos 94% avaliados) refletem um Benchmark sintético em que "vulnerável" ≈ "usa `Random`"; não indicam desempenho em código real.

## CRYPTO001 (CWE 327, categoria crypto)

**Data: 03/11/2026.** Contrato: `docs/contrato_CRYPTO001.md`. Código: `src/regras/crypto.py`. Exemplos: `exemplos_dev/crypto001/` (5). Testes: `tests/test_crypto.py` (7).

### Decisões
- Alvo: `Cipher.getInstance(transformação)`. Fraco: algoritmos DES, DESede, TripleDES, RC2, RC4, ARCFOUR; modo ECB (exceto RSA, onde "ECB" é só marcador da API); `AES` sem modo (a documentação do JCA/SunJCE informa que assume ECB).
- Blowfish **não** entra na lista (decisão conservadora, declarada). `KeyGenerator`, `SecretKeySpec`, IV fixo, tamanho de chave e padding oracle **não** são cobertos.
- Resolução do argumento: igual à HASH001 (literal ou variável com literal; senão limitação).

### Tentativas
Uma versão só. Regra **não ajustada** após o piloto.

### Resultados (Benchmark, CWE 327: 246 casos, 130 vulneráveis, 116 seguros)
| Execução | n por classe | TP | FP | TN | FN | Avaliados/planejados | Cobertura | Precisão | Recall |
|---|---|---|---|---|---|---|---|---|---|
| piloto (semente 42) | 10 | 6 | 0 | 9 | 0 | 15/20 | 75% | 1,00 | 1,00 |
| **avaliação final** (semente 2026, disjunta) | 50 | 36 | 0 | 39 | 0 | 75/100 | **75%** | 1,00 | 1,00 |

Não avaliados na final: 25 (14 vulneráveis, 11 seguros), todos `parcial` pela mesma causa: transformação em `getInstance` não literal. Não investigada lendo o Benchmark.

### Limitações
As do contrato. Observação: precisão e recall 1,00 valem só para os 75% avaliados; os 25% parciais podem esconder erros.

## COOKIE001 (CWE 614, categoria securecookie)

**Data: 03/11/2026.** Contrato: `docs/contrato_COOKIE001.md`. Código: `src/regras/cookie.py`. Exemplos: `exemplos_dev/cookie001/` (8). Testes: `tests/test_cookie.py` (12).

### Decisões
- **Viável, sem cortar**: a regra de ausência foi feita rastreando o objeto `Cookie` **por variável local** (estado: Secure ligado/desligado/não definido/indeterminado), em ordem linear. Isso dependeu da extensão do parser que converte `new Cookie(...)` em chamada, e das chamadas dentro de construções (`Instrucao.chamadas`). `fluxo.py` não foi alterado: a regra percorre `metodo.instrucoes` ela mesma.
- Achado em `X.addCookie(c)` quando `c` não teve `setSecure(true)` antes, ou teve `setSecure(false)`, ou é `new Cookie(...)` inline.
- Indeterminado (limitação, nunca "seguro"): `setSecure` dentro de if/for/catch; cookie passado a outro método, copiado, reatribuído ou escrito em construção opaca; cookie vindo de parâmetro/campo/`getCookies`; `setSecure(true)` **depois** de `addCookie` (o momento em que o contêiner monta o cabeçalho não é garantido pela API). Nesse último caso o achado já emitido é retirado e substituído por limitação.
- Fora do escopo: `Set-Cookie` via `setHeader/addHeader`; imposição de Secure por `web.xml`/servidor (possível FP).
- Erro encontrado e corrigido durante os testes (antes de qualquer piloto): `setSecure` após `addCookie` gerava achado em vez de limitação, contra o contrato; corrigido com retirada do achado.

### Tentativas
Uma versão (com a correção acima, anterior ao piloto). Regra **não ajustada** após o piloto.

### Resultados (Benchmark, CWE 614: 67 casos, 36 vulneráveis, 31 seguros)
O pool seguro é pequeno (31): piloto usou 10 por classe e a avaliação final **20 por classe** (n reduzido de 50, o máximo disjunto era 21 seguros).
| Execução | n por classe | TP | FP | TN | FN | Avaliados/planejados | Cobertura | Precisão | Recall |
|---|---|---|---|---|---|---|---|---|---|
| piloto (semente 42) | 10 | 10 | 0 | 10 | 0 | 20/20 | 100% | 1,00 | 1,00 |
| **avaliação final** (semente 2026, disjunta) | 20 | 20 | 0 | 20 | 0 | 40/40 | **100%** | 1,00 | 1,00 |

Zero limitações nas duas amostras. Resultado perfeito em 60 dos 67 casos (89%); amostra pequena e Benchmark sintético, não generalizável. Os 7 casos restantes não foram avaliados.

### Limitações
As do contrato. Em código real, a configuração do servidor pode forçar Secure (FP) e cookies configurados por métodos auxiliares geram `parcial`.

## CMDI001 (CWE 78, categoria cmdi) — primeira regra de fluxo da Fase B

**Data: 03/11/2026.** Contrato: `docs/contrato_CMDI001.md`. Código: `src/regras/cmdi.py` (sobre `RegraFluxo` em `comum.py`). Exemplos: `exemplos_dev/cmdi001/` (6). Testes: `tests/test_cmdi.py` (11).

### Decisões
- Fontes iguais às da SQLI001. Destinos: `X.exec(cmd, ...)` (só o 1º argumento), `new ProcessBuilder(...)` e `X.command(...)` (todos os argumentos).
- Extensão do parser: `new T[]{a, b}` e `{a, b}` viram concatenação dos elementos (para `exec(String[])`).
- **Critério de limitação por construção diferente da SQLI001** (decisão tomada depois do piloto, ver abaixo): em regras novas de fluxo, `if/for/while/switch/catch...` só é limitação se esconde um **destino** da regra. Variáveis escritas dentro já viram desconhecidas no fluxo e, se chegarem a um destino visível, geram a limitação "origem do argumento". A SQLI001 continua com o critério amplo (toda construção é limitação), portanto os números não são diretamente comparáveis.

### Tentativas e resultados
1. **Versão 1** (critério amplo, igual à SQLI001). Piloto (n=10, semente 42) e avaliação final (n=50, semente 2026): **TP=FP=TN=FN=0, cobertura 0%** nas duas (20/20 e 100/100 arquivos `parcial`). Limitações: `if` em 93 dos 100 arquivos, `exec` com origem indeterminada em 75, `switch` 18, `while` 14, `command` 11. Guardado em `resultados/2026-11-03_cmdi001_piloto_v1` e `..._avaliacao_final_v1`.
2. **Versão 2** (critério restrito a construções que escondem destino). Motivo: cobertura 0% com `if` em quase todo arquivo; a mudança é de rigor do critério, não de lista de fontes/destinos, e não olhei código do Benchmark. A amostra final de 2026 já tinha sido vista, então foi **descartada para fins de avaliação** e refeita com **nova semente (2027)**, disjunta do piloto e da final v1 (lista de excluídos em `resultados/2026-11-03_cmdi001_excluidos_v1.json`).

| Execução | Regra | n por classe | TP | FP | TN | FN | Avaliados/planejados | Cobertura |
|---|---|---|---|---|---|---|---|---|
| piloto v1 (semente 42) | v1 | 10 | 0 | 0 | 0 | 0 | 0/20 | 0% |
| final v1 (semente 2026) | v1 | 50 | 0 | 0 | 0 | 0 | 0/100 | 0% |
| piloto v2 (semente 42) | v2 | 10 | 0 | 0 | 0 | 0 | 0/20 | 0% |
| **avaliação final** (semente 2027, disjunta de ambas) | v2 | 50 | 0 | 0 | 0 | 0 | 0/100 | **0%** |

Com a v2 as construções deixaram de ser a causa. Restaram só limitações "origem do argumento" em `exec` (73 arquivos), `command` (14) e `new ProcessBuilder` (13). Pelos textos das limitações (saída do próprio relatório, não código do Benchmark): argumentos como `cmd + bar` e listas (`argList`, `args`) montadas por `List.add` chegam ao destino com origem desconhecida. **Precisão e recall não calculáveis (nenhum caso avaliado).** Para contexto, a SQLI001 (motor idêntico) teve cobertura 0% no piloto e 2% na final.

### Necessidades registradas para o motor de fluxo (`src/fluxo.py` NÃO alterado, pois pode ser estendido por outro agente)
1. **Junção de ramos** (`if/else`, `switch`, operador ternário): hoje a variável escrita em ramo vira "desconhecida"; uma análise que una os estados dos ramos permitiria concluir (externa se algum ramo for externo).
2. **Propagação por coleções**: `lista.add(x)` deveria contaminar `lista` para `new ProcessBuilder(lista)`.
3. **Fontes via métodos auxiliares** do projeto analisado (não confirmado como causa; a lista de fontes só deve ser revista depois de fixar a amostra final, conforme `docs/decisoes.md`).
Sem isso, regras de fluxo medidas neste Benchmark têm cobertura próxima de zero; é um limite do motor, não da especificação da regra.

### Limitações
As do contrato. Os exemplos em `exemplos_dev/cmdi001/` mostram que a regra funciona em código linear simples (achados em 01, 03, 04), mas isso **não** mede desempenho em código real.

## PATH001 (CWE 22, categoria pathtraver)

**Data: 03/11/2026.** Contrato: `docs/contrato_PATH001.md`. Código: `src/regras/pathtraver.py`. Exemplos: `exemplos_dev/path001/` (5). Testes: `tests/test_pathtraver.py` (7).

### Decisões
- Destinos: `new File(...)` (todos os argumentos), `new FileInputStream/FileOutputStream/FileReader/FileWriter/RandomAccessFile(...)` (só o 1º argumento), `Paths.get/Path.of(...)` (todos). Fontes da SQLI001. Critério de limitação por construção restrito a destinos escondidos (igual à CMDI001).
- Possível FP assumido por seguir o roadmap: `new File(x)` com `x` externo é sinalizado mesmo se usado só para `getName()` (exemplo 04). `Files.*` e `getResourceAsStream` fora desta versão.
- Sem normalização/validação modelada: chamadas de método tornam o valor desconhecido (limitação).

### Tentativas
Uma versão. Não ajustada após o piloto.

### Resultados (Benchmark, CWE 22: 268 casos, 133 vulneráveis, 135 seguros)
| Execução | n por classe | TP | FP | TN | FN | Avaliados/planejados | Cobertura |
|---|---|---|---|---|---|---|---|
| piloto (semente 42) | 10 | 0 | 0 | 0 | 0 | 0/20 | 0% |
| **avaliação final** (semente 2026, disjunta) | 50 | 0 | 0 | 0 | 0 | 0/100 | **0%** |

Todos os 100 arquivos da final são `parcial`: "origem do argumento" em `new File(fileName)` (22), `new FileInputStream(new File(...))` (14), `new FileOutputStream(...)` (10), `Paths.get(...)` (10); também argumentos que são campos estáticos qualificados (`Classe.CONSTANTE`, tratados como desconhecidos) e `try-with-resources` (6). Precisão e recall **não calculáveis**. Mesma causa de fundo da CMDI001 (ver "Necessidades registradas para o motor de fluxo"), mais o fato de o motor tratar acesso a campo estático (`A.B`) como desconhecido.

## LDAPI001 (CWE 90, categoria ldapi)

**Data: 03/11/2026.** Contrato: `docs/contrato_LDAPI001.md`. Código: `src/regras/ldapi.py`. Exemplos: `exemplos_dev/ldapi001/` (5). Testes: `tests/test_ldapi.py` (6).

### Decisões
- Destino: `X.search(nome, filtro, ...)` com 2+ argumentos; verificados o 1º (DN base) e o 2º (filtro). O vetor `Object[]` do filtro parametrizado `{0}` não é verificado (forma correta da API). Fontes da SQLI001; critério de construção restrito a destinos escondidos.

### Tentativas
Uma versão. Não ajustada após o piloto.

### Resultados (Benchmark, CWE 90: 59 casos, 27 vulneráveis, 32 seguros)
Categoria pequena: piloto com **n=5** por classe e avaliação final com **n=20** por classe (disjunta).
| Execução | n por classe | TP | FP | TN | FN | Avaliados/planejados | Cobertura |
|---|---|---|---|---|---|---|---|
| piloto (semente 42) | 5 | 0 | 0 | 0 | 0 | 0/10 | 0% |
| **avaliação final** (semente 2026, disjunta) | 20 | 0 | 0 | 0 | 0 | 0/40 | **0%** |

Os 40 arquivos da final ficaram `parcial` por uma única causa: origem indeterminada do argumento de `search` (o valor do filtro/DN não é externo reconhecido nem constante). Precisão e recall **não calculáveis**. Mesma causa de fundo da CMDI001/PATH001.

## XPATH001 (CWE 643, categoria xpathi)

**Data: 03/11/2026.** Contrato: `docs/contrato_XPATH001.md`. Código: `src/regras/xpathi.py`. Exemplos: `exemplos_dev/xpath001/` (5). Testes: `tests/test_xpathi.py` (6).

### Decisões
- Destino: `X.evaluate(expr, ...)` e `X.compile(expr)`; só o 1º argumento (a expressão). Fontes da SQLI001; critério de construção restrito a destinos escondidos.
- **FP conhecido assumido**: `Pattern.compile(entradaExterna)` é sinalizado (sem análise de tipos; não abri exceção por nome). Há teste que documenta isso.

### Tentativas
Uma versão. Não ajustada após o piloto.

### Resultados (Benchmark, CWE 643: 35 casos, 15 vulneráveis, 20 seguros)
Categoria muito pequena: piloto **n=5** por classe; avaliação final **n=10** por classe (disjunta; restavam 10 vulneráveis).
| Execução | n por classe | TP | FP | TN | FN | Avaliados/planejados | Cobertura |
|---|---|---|---|---|---|---|---|
| piloto (semente 42) | 5 | 0 | 0 | 0 | 0 | 0/10 | 0% |
| **avaliação final** (semente 2026, disjunta) | 10 | 0 | 0 | 0 | 0 | 0/20 | **0%** |

Os 20 arquivos da final ficaram `parcial`: origem indeterminada do argumento de `compile` (14) e `evaluate` (6). Precisão e recall **não calculáveis**. Mesma causa de fundo das demais regras de fluxo.

## TRUST001 (CWE 501, categoria trustbound)

**Data: 03/11/2026.** Contrato: `docs/contrato_TRUST001.md`. Código: `src/regras/trustbound.py`. Exemplos: `exemplos_dev/trust001/` (5). Testes: `tests/test_trustbound.py` (7).

### Decisões
- Destino: `S.setAttribute(nome, valor)` / `S.putValue(nome, valor)`, verificando os dois argumentos (chave controlada pelo usuário também mistura dados não confiáveis na sessão). `S` é sessão se for chamada a `getSession(...)` ou variável local que recebeu `getSession(...)` (rastreio por variável; reatribuída deixa de valer).
- **Falso negativo silencioso declarado**: sessão vinda de parâmetro/campo não é reconhecida (sem tipos, `request.setAttribute` e `session.setAttribute` não se distinguem pelo nome do método). Teste documenta isso.

### Tentativas
Uma versão. Não ajustada após o piloto.

### Resultados (Benchmark, CWE 501: 126 casos, 83 vulneráveis, 43 seguros)
Piloto n=10 por classe; final **n=30** por classe (restavam 33 seguros).
| Execução | n por classe | TP | FP | TN | FN | Avaliados/planejados | Cobertura |
|---|---|---|---|---|---|---|---|
| piloto (semente 42) | 10 | 0 | 0 | 0 | 0 | 0/20 | 0% |
| **avaliação final** (semente 2026, disjunta) | 30 | 0 | 0 | 0 | 0 | 0/60 | **0%** |

Todos os 60 arquivos da final `parcial`, uma só causa: origem indeterminada dos argumentos de `...getSession().setAttribute/putValue`. Precisão e recall **não calculáveis**.

## Síntese e hipótese do roadmap (03/11/2026)

Hipótese: "regras de padrão cobrem mais que as de fluxo". **Resultado medido (amostras finais disjuntas dos pilotos):**

| Regra | Tipo | n por classe | Avaliados/planejados | Cobertura | TP | FP | TN | FN |
|---|---|---|---|---|---|---|---|---|
| HASH001 | padrão | 50 | 72/100 | 72% | 36 | 0 | 36 | 0 |
| WEAKRAND001 | padrão | 50 | 94/100 | 94% | 50 | 0 | 44 | 0 |
| CRYPTO001 | padrão | 50 | 75/100 | 75% | 36 | 0 | 39 | 0 |
| COOKIE001 | padrão (ausência) | 20 | 40/40 | 100% | 20 | 0 | 20 | 0 |
| CMDI001 | fluxo | 50 | 0/100 | 0% | 0 | 0 | 0 | 0 |
| PATH001 | fluxo | 50 | 0/100 | 0% | 0 | 0 | 0 | 0 |
| LDAPI001 | fluxo | 20 | 0/40 | 0% | 0 | 0 | 0 | 0 |
| XPATH001 | fluxo | 10 | 0/20 | 0% | 0 | 0 | 0 | 0 |
| TRUST001 | fluxo | 30 | 0/60 | 0% | 0 | 0 | 0 | 0 |
| SQLI001 (já existente, referência) | fluxo | 50 | 2/100 | 2% | 0 | 0 | 2 | 0 |

A hipótese é **sustentada nesta amostra e neste benchmark**: as quatro regras de padrão cobriram de 72% a 100% (sem erro entre os casos avaliados); as cinco regras de fluxo novas, 0%, igual ao que a SQLI001 já tinha (2%). Ressalvas: (a) as regras de padrão só ficaram altas depois de expor ao parser as chamadas dentro de `if/catch` (HASH001 v1 tinha 30%); (b) precisão/recall 1,00 valem apenas para os casos avaliados e o Benchmark é sintético; (c) a causa do 0% nas regras de fluxo é o motor linear (ramos, coleções e valores que atravessam métodos auxiliares), não a especificação dos destinos; os exemplos de `exemplos_dev/` mostram que as regras de fluxo detectam os casos lineares; (d) causa exata de o valor externo nunca ser reconhecido no Benchmark **não foi confirmada** (não foi permitido ler o código); hipótese a verificar depois da amostra final: as fontes do Benchmark passam por métodos auxiliares/decodificação (`URLDecoder.decode` etc.), que o motor trata como desconhecido.

## Pendências para o orquestrador

1. **Aprovação do orientador do escopo (M8 a M11): NÃO existe.** Nada aqui afirma aprovação.
2. Integrar este diário a `docs/decisoes.md` e as limitações a `docs/limitacoes.md`; atualizar `README.md` e `docs/roadmap_vulnerabilidades.md` (hoje dizem "nada além da SQLI001 está implementado").
3. `src/regras/__init__.py` tem uma linha de import por regra; uma regra XSS de outro agente deve ser acrescentada sem remover as demais. `tests/test_interpretador.py` foi alterado em uma linha (`analisar_pasta(EX, ["SQLI001"])`): mantenha esse filtro ao mesclar.
4. Decidir se o critério restrito de construções (CMDI001 em diante) é retroportado à SQLI001 (aumentaria cobertura; mudaria o contrato e exigiria nova medição).
5. Necessidades de `src/fluxo.py` (não alterado): junção de ramos, propagação por coleções, tratamento de campos estáticos qualificados (`Classe.CONSTANTE`) como constantes. Sem isso as regras de fluxo medem ~0% no Benchmark.
6. M11 (revisão humana da IA em ~20 relatórios) **não foi feita** por este agente (não é implementação de regra e a IA não deve ser rodada).
