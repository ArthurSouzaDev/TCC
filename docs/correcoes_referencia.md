# Correções de referência dos achados auditados

**Data:** 19/11/2026 · **Origem:** auditoria das correções sugeridas pela IA na execução `20261119T132615`
(projeto `vulnerable-java-webapp`, 11 achados), registrada em `prompt-correcao-vulnerabilidades.md`, documento do
autor, fora do repositório.

Para cada item: o problema da sugestão da IA (prompt v2), o **bloco Java corrigido** (substitui as linhas indicadas
do arquivo original) e a **diretriz** que passou a ser enviada à IA no prompt v3 (`diretriz_ia` em
`src/regras/guia.py`).

## Como foi verificado

`tests/test_correcoes_referencia.py` aplica cada bloco ao arquivo original (`tests/correcoes_referencia/<regra>/`)
e confere: (1) o original tem o achado; (2) o intervalo cabe no trecho que a IA recebe; (3) o arquivo corrigido não
tem erro de sintaxe no parser do projeto (tree-sitter); (4) o scanner não sinaliza mais a regra, exceto PATH001 e
CMDI001 (validação por `if`, ver notas); (5) os pontos da auditoria estão no código.

**Não foi compilado:** a máquina só tem o JRE 8, sem `javac` (decisão do JDK pendente, #50). A checagem de sintaxe
não garante que os tipos e métodos existam.

## Requisitos gerais (prompt v3, regra 4)

- compilar no Java 17 só com a API padrão (`java.*`, `javax.*`) e o que existe no trecho; nada de bibliotecas
  externas nem de classes inexistentes; classe auxiliar só dentro do próprio código (classe anônima ou lambda);
- listar em `imports` as classes novas (nome completo); a interface as acrescenta no diff;
- verificar `null` antes de chamar métodos em valores de `getParameter` e outras entradas;
- validações que falham fechadas;
- não repetir chamadas com efeito colateral (ex.: `doFinal`) — acrescentado depois do piloto real.

O interpretador também gera um **aviso** quando o código sugerido usa um pacote fora da plataforma Java
(ex.: `org.owasp.encoder`), sem descartar a resposta.

## 1. Path Traversal (`F-0003` / `PATH001`)

**Problema na sugestão da IA (v2):** `startsWith("/var/www/uploads/")` permite desvio por prefixo (`/var/www/uploads_malicioso`) e não trata `reportName == null`.

**Bloco corrigido** — substitui as linhas 13 a 15 de `controller/DocumentController.java`:

```java
        String reportName = request.getParameter("file");
        if (reportName == null || reportName.isEmpty()) {
            throw new IllegalArgumentException("Nome do relatório obrigatório");
        }
        File baseDir = new File("/var/www/uploads");
        File reportFile = new File(baseDir, reportName);
        // o separador no fim impede o desvio por prefixo (ex.: /var/www/uploads_malicioso)
        String basePath = baseDir.getCanonicalPath() + File.separator;
        if (!reportFile.getCanonicalPath().startsWith(basePath)) {
            throw new SecurityException("Acesso fora do diretório permitido");
        }
        return new FileInputStream(reportFile);
```

**Diretriz para a IA:** Verifique null (e vazio) antes. Monte o arquivo com new File(pastaBase, nome) e compare arquivo.getCanonicalPath() com pastaBase.getCanonicalPath() + File.separator usando startsWith; comparar com o texto da pasta sem o separador deixa passar /pasta_maliciosa.

**Orientação fixa (exibida ao usuário):** Não use a entrada como caminho: mapeie um identificador para arquivos permitidos, ou recuse valor nulo, resolva o caminho canônico e confira que ele começa com o caminho canônico da pasta base seguido do separador (File.separator), para evitar o desvio por prefixo (ex.: /uploads_malicioso).

> O scanner **continua sinalizando** este arquivo: a defesa é o `if` com o caminho canônico, e o motor linear não reconhece validação por `if` como proteção (#20). Não indica erro na correção.

## 2. OS Command Injection (`F-0004` / `CMDI001`)

**Problema na sugestão da IA (v2):** Faltava verificar `targetHost == null` antes de `targetHost.matches(...)`.

**Bloco corrigido** — substitui as linhas 11 a 12 de `controller/SystemController.java`:

```java
        String targetHost = request.getParameter("host");
        // nulo, caracteres fora da lista permitida ou início com '-' (seria lido como opção do ping): recusa
        if (targetHost == null || !targetHost.matches("[a-zA-Z0-9.-]{1,253}") || targetHost.startsWith("-")) {
            throw new IllegalArgumentException("Host inválido");
        }
        return new ProcessBuilder("ping", "-c", "1", targetHost).start();
```

**Diretriz para a IA:** Verifique null ANTES de qualquer método no valor. Aceite só uma lista permitida (ex.: regex de caracteres seguros, com tamanho máximo) e recuse valor que comece com '-'. Use ProcessBuilder com o comando e cada argumento separados; nunca concatene a entrada num texto de comando.

**Orientação fixa (exibida ao usuário):** Evite montar comandos com a entrada. Se for inevitável, use ProcessBuilder com argumentos separados e aceite só valores de uma lista permitida (recusando valor nulo e valor que comece com '-', que seria lido como opção do comando).

> O scanner **continua sinalizando** este arquivo, pelo mesmo motivo do PATH001 (validação por `if`, #20). A recusa de valor iniciado por `-` evita que o host seja lido como opção do `ping`.

## 3. Cross-Site Scripting (`F-0006` / `XSS001`)

**Problema na sugestão da IA (v2):** Usava `org.owasp.encoder.Encode`, que não está no `pom.xml` do projeto.

**Bloco corrigido** — substitui as linhas 24 a 27 de `controller/UserController.java`:

```java
        String displayName = request.getParameter("displayName");
        // escape HTML em Java puro (sem biblioteca externa); '&' primeiro para não escapar duas vezes
        String safeName = displayName == null ? "" : displayName
                .replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
                .replace("\"", "&quot;").replace("'", "&#x27;");
        response.setContentType("text/html;charset=UTF-8");
        PrintWriter out = response.getWriter();
        out.println("<div class='banner'>Bem-vindo, " + safeName + "!</div>");
```

**Diretriz para a IA:** Escape em Java puro, sem biblioteca externa: se o valor for null, use ""; depois troque, nesta ordem, & por &amp;, < por &lt;, > por &gt;, " por &quot; e ' por &#x27;.

**Orientação fixa (exibida ao usuário):** Escape a saída conforme o contexto antes de escrevê-la no HTML: troque &, <, >, " e ' pelas entidades (&amp; &lt; &gt; &quot; &#x27;), em Java puro ou com uma biblioteca já declarada no projeto (ex.: OWASP Java Encoder), ou use um template que escape automaticamente.

## 4. LDAP Injection (`F-0007` / `LDAPI001`)

**Problema na sugestão da IA (v2):** O escape não seguia a RFC 4515 (códigos hexadecimais) e não tratava `uid == null`.

**Bloco corrigido** — substitui as linhas 13 a 14 de `service/DirectoryService.java`:

```java
        String uid = request.getParameter("uid");
        if (uid == null || uid.isEmpty()) {
            throw new IllegalArgumentException("uid obrigatório");
        }
        // escape de filtro LDAP pela RFC 4515 (código hexadecimal de cada caractere especial)
        StringBuilder safeUid = new StringBuilder();
        for (char c : uid.toCharArray()) {
            switch (c) {
                case '\\': safeUid.append("\\5c"); break;
                case '*': safeUid.append("\\2a"); break;
                case '(': safeUid.append("\\28"); break;
                case ')': safeUid.append("\\29"); break;
                case '\0': safeUid.append("\\00"); break;
                default: safeUid.append(c);
            }
        }
        String searchFilter = "(uid=" + safeUid + ")";
```

**Diretriz para a IA:** Verifique null (e vazio) antes de usar o valor. Escape pela RFC 4515 com códigos hexadecimais: \ vira \5c, * vira \2a, ( vira \28, ) vira \29 e o caractere NUL vira \00 (troque a barra primeiro, ou percorra caractere a caractere com StringBuilder).

**Orientação fixa (exibida ao usuário):** Recuse valor nulo e escape os caracteres especiais do filtro LDAP pela RFC 4515 (\ -> \5c, * -> \2a, ( -> \28, ) -> \29, NUL -> \00), ou passe o valor como argumento do filtro ("(uid={0})" com filterArgs), ou aceite só valores de uma lista permitida.

> Alternativa equivalente e mais curta: `ctx.search(base, "(uid={0})", new Object[]{uid}, controls)`; o JNDI escapa os argumentos do filtro.

## 5. XPath Injection (`F-0008` / `XPATH001`)

**Problema na sugestão da IA (v2):** Instanciava `MapVariableResolver`, classe que não existe: não compila.

**Bloco corrigido** — substitui as linhas 12 a 16 de `service/XmlConfigService.java`:

```java
        String username = request.getParameter("user");
        String password = request.getParameter("pass");
        if (username == null || password == null) {
            throw new IllegalArgumentException("Usuário e senha obrigatórios");
        }
        XPath xpath = XPathFactory.newInstance().newXPath();
        // variáveis XPath ($u, $p): a entrada nunca entra no texto da expressão
        xpath.setXPathVariableResolver(nome -> {
            switch (nome.getLocalPart()) {
                case "u": return username;
                case "p": return password;
                default: return null;
            }
        });
        return xpath.evaluate("/users/user[@name=$u and @password=$p]/role/text()", configDoc);
```

**Diretriz para a IA:** Use variáveis na expressão ($u, $p) e implemente o XPathVariableResolver no próprio código, como lambda (nome -> ...) que olha nome.getLocalPart() e devolve o valor; não referencie classe auxiliar que não existe no trecho. Verifique null antes.

**Orientação fixa (exibida ao usuário):** Use variáveis XPath ($nome na expressão, resolvidas por um XPathVariableResolver) em vez de concatenar a entrada, recusando valores nulos.

## 6. Criptografia fraca (`F-0011` / `CRYPTO001`)

**Problema na sugestão da IA (v2):** Trocava para `AES/GCM/NoPadding` sem gerar o IV nem passar `GCMParameterSpec` ao `cipher.init`.

**Bloco corrigido** — substitui as linhas 27 a 31 de `util/SecurityUtils.java`:

```java
// acrescentar no topo do arquivo
import java.nio.ByteBuffer;
import java.security.SecureRandom;
import javax.crypto.spec.GCMParameterSpec;
```

```java
        KeyGenerator keyGen = KeyGenerator.getInstance("AES");
        keyGen.init(256);
        SecretKey key = keyGen.generateKey();
        // IV (nonce) de 12 bytes, aleatório e novo a cada cifragem; tag de autenticação de 128 bits
        byte[] iv = new byte[12];
        new SecureRandom().nextBytes(iv);
        GCMParameterSpec gcmSpec = new GCMParameterSpec(128, iv);
        Cipher cipher = Cipher.getInstance("AES/GCM/NoPadding");
        cipher.init(Cipher.ENCRYPT_MODE, key, gcmSpec);
        byte[] cifrado = cipher.doFinal(data);
        // o IV não é secreto, mas é necessário para decifrar: vai junto, no início do resultado
        return ByteBuffer.allocate(iv.length + cifrado.length).put(iv).put(cifrado).array();
```

**Diretriz para a IA:** Para AES/GCM/NoPadding: gere um IV novo de 12 bytes com java.security.SecureRandom, crie javax.crypto.spec.GCMParameterSpec(128, iv) e chame cipher.init(Cipher.ENCRYPT_MODE, chave, spec). Inclua no intervalo substituído a linha do cipher.init e devolva o IV junto com o cifrado. Chame cipher.doFinal UMA vez e guarde o resultado numa variável: cifrar de novo com o mesmo IV lança IllegalStateException no GCM. Liste os imports.

**Orientação fixa (exibida ao usuário):** Use AES em modo autenticado (AES/GCM/NoPadding) com chave de tamanho adequado e um IV (nonce) de 12 bytes gerado por SecureRandom a cada cifragem, passado em GCMParameterSpec(128, iv); guarde o IV junto com o texto cifrado (ele não é secreto) para decifrar.

> A chave continua sendo gerada e descartada dentro do método, como no original: decifrar exige guardar a chave (gerenciamento de chaves está fora do trecho e do escopo da correção).

## Piloto real com o prompt v3 (19/11/2026)

Uma requisição com o mesmo projeto. O principal (`gemini-3.5-flash-lite`) respondeu 503; a reserva
(`gemini-3.1-flash-lite`) respondeu os 11 achados em 69 s, sem rejeições nem avisos. Resposta em
`resultados/tmp/piloto_v3/interpretacao_1.json` (fora do Git).

| Achado | Requisitos da auditoria | Sintaxe | Scanner ainda sinaliza |
|---|---|---|---|
| F-0003 PATH001 | todos (null, canônico + `File.separator`) | ok | sim (validação por `if`, #20) |
| F-0004 CMDI001 | todos (null, `-`, ProcessBuilder) | ok | sim (validação por `if`, #20) |
| F-0006 XSS001 | todos (escape em Java puro, sem `org.owasp`) | ok | não |
| F-0007 LDAPI001 | todos (null, `\5c \2a \28 \29 \00`) | ok | não |
| F-0008 XPATH001 | todos (resolver por lambda, sem `MapVariableResolver`) | ok | não |
| F-0011 CRYPTO001 | todos (IV de 12 bytes, `GCMParameterSpec(128, iv)`) | ok | não |

**Erro encontrado na revisão manual:** no CRYPTO001 a IA chamou `cipher.doFinal(data)` **duas vezes**; no GCM, a
segunda cifragem com o mesmo IV lança `IllegalStateException` (compila, mas falha ao rodar). A instrução geral e a
diretriz da regra foram reforçadas. A segunda requisição para confirmar o reforço recebeu 503 nos dois modelos
(sobrecarga do Google): **a confirmação com a IA real está pendente**.
