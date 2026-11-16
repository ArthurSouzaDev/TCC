# Piloto do prompt v2 (gemini-3.5-flash)

Status: **ok** · tempo 83.709 s · tentativas 1 · prompt v2


| Achado | Arquivo | Regra | Código corrigido? | Achado da regra sumiu (scanner, sem compilar)? | Estado após |
|---|---|---|---|---|---|
| F-0001 | `exemplos_dev/01_concatenado.java` | SQLI001 | sim (linhas 8-9) | sim | concluido |
| F-0002 | `exemplos_dev/cmdi001/01_exec_concatenado.java` | CMDI001 | sim (linhas 7-8) | **não** | concluido |
| F-0003 | `exemplos_dev/cookie001/01_sem_secure.java` | COOKIE001 | sim (linhas 7-7) | sim | concluido |
| F-0004 | `exemplos_dev/crypto001/01_des.java` | CRYPTO001 | sim (linhas 6-6) | sim | concluido |
| F-0005 | `exemplos_dev/hash001/01_md5.java` | HASH001 | sim (linhas 6-6) | sim | concluido |
| F-0006 | `exemplos_dev/xss/01_vulneravel.java` | XSS001 | sim (linhas 8-8) | sim | concluido |

Revisão humana pendente: o scanner não sinalizar mais NÃO prova que a correção está certa (ela pode não compilar ou mudar o comportamento).

## F-0001 · SQLI001 · `exemplos_dev/01_concatenado.java`

**Explicação:** O código concatena diretamente o parâmetro id obtido da requisição na consulta SQL executada no banco de dados. Isso é perigoso pois permite que um atacante altere a estrutura da consulta via SQL Injection para acessar ou manipular dados não autorizados. A correção utiliza PreparedStatement com parâmetros parametrizados (?), garantindo que a entrada seja tratada unicamente como valor literal.

**Correção:** Substituir a concatenação de strings na consulta SQL por um PreparedStatement parametrizado.

```diff
--- a/exemplos_dev/01_concatenado.java
+++ b/exemplos_dev/01_concatenado.java
@@ -6,6 +6,7 @@
     public void buscar(HttpServletRequest request, Statement stmt) throws SQLException {
         String id = request.getParameter("id");
-        String sql = "SELECT * FROM users WHERE id = '" + id + "'";
-        stmt.executeQuery(sql);
+        PreparedStatement pstmt = stmt.getConnection().prepareStatement("SELECT * FROM users WHERE id = ?");
+        pstmt.setString(1, id);
+        pstmt.executeQuery();
     }
 }
```

## F-0002 · CMDI001 · `exemplos_dev/cmdi001/01_exec_concatenado.java`

**Explicação:** O código concatena uma entrada de usuário não confiável para construir o comando executado no sistema operacional. Essa prática permite injeção de comandos, onde um atacante pode executar instruções arbitrárias no servidor. A correção utiliza a classe ProcessBuilder repassando os argumentos de forma separada, impedindo a interpretação maliciosa por um interpretador de comandos.

**Correção:** Utilizar ProcessBuilder passando o comando e seus argumentos em um array ou lista de strings separadas.

```diff
--- a/exemplos_dev/cmdi001/01_exec_concatenado.java
+++ b/exemplos_dev/cmdi001/01_exec_concatenado.java
@@ -5,6 +5,6 @@
     public void rodar(HttpServletRequest request) throws Exception {
         String host = request.getParameter("host");
-        String cmd = "ping -c 1 " + host;
-        Runtime.getRuntime().exec(cmd);
+        ProcessBuilder pb = new ProcessBuilder("ping", "-c", "1", host);
+        pb.start();
     }
 }
```

## F-0003 · COOKIE001 · `exemplos_dev/cookie001/01_sem_secure.java`

**Explicação:** O código adiciona um cookie de sessão à resposta HTTP sem definir o atributo Secure. Sem esse atributo, o navegador pode transmitir o cookie através de conexões HTTP não criptografadas, expondo o identificador de sessão a interceptações na rede. A correção invoca c.setSecure(true) no objeto Cookie antes de adicioná-lo à resposta.

**Correção:** Ativar a flag Secure no cookie chamando c.setSecure(true) antes de enviá-lo na resposta.

```diff
--- a/exemplos_dev/cookie001/01_sem_secure.java
+++ b/exemplos_dev/cookie001/01_sem_secure.java
@@ -6,4 +6,5 @@
         Cookie c = new Cookie("sessao", "abc");
         c.setHttpOnly(true);
+        c.setSecure(true);
         response.addCookie(c);
     }
```

## F-0004 · CRYPTO001 · `exemplos_dev/crypto001/01_des.java`

**Explicação:** O método solicita uma instância do algoritmo de criptografia DES para cifrar dados. O algoritmo DES é considerado fraco devido ao tamanho reduzido de sua chave, sendo vulnerável a ataques modernos de força bruta. A correção altera a transformação para utilizar o algoritmo AES em modo autenticado (AES/GCM/NoPadding).

**Correção:** Substituir a transformação DES/CBC/PKCS5Padding pelo algoritmo seguro AES/GCM/NoPadding.

```diff
--- a/exemplos_dev/crypto001/01_des.java
+++ b/exemplos_dev/crypto001/01_des.java
@@ -4,5 +4,5 @@
 public class Des {
     public Cipher cifra() throws Exception {
-        Cipher c = Cipher.getInstance("DES/CBC/PKCS5Padding");
+        Cipher c = Cipher.getInstance("AES/GCM/NoPadding");
         return c;
     }
```

## F-0005 · HASH001 · `exemplos_dev/hash001/01_md5.java`

**Explicação:** O código utiliza o algoritmo de hash MD5 para processar a senha fornecida. O MD5 possui vulnerabilidades criptográficas conhecidas e não oferece resistência a colisões, tornando-o totalmente inadequado para proteção de dados sensíveis. A correção substitui o MD5 pelo algoritmo seguro SHA-256 na instância de MessageDigest.

**Correção:** Substituir a instância de algoritmo MD5 por SHA-256 no MessageDigest.

```diff
--- a/exemplos_dev/hash001/01_md5.java
+++ b/exemplos_dev/hash001/01_md5.java
@@ -4,5 +4,5 @@
 public class Md5 {
     public byte[] resumo(String senha) throws Exception {
-        MessageDigest md = MessageDigest.getInstance("MD5");
+        MessageDigest md = MessageDigest.getInstance("SHA-256");
         return md.digest(senha.getBytes());
     }
```

## F-0006 · XSS001 · `exemplos_dev/xss/01_vulneravel.java`

**Explicação:** O código obtém uma entrada do usuário e a concatena diretamente no corpo da resposta HTML devolvida ao cliente. Isso permite ataques de Cross-Site Scripting (XSS Refletido), onde scripts maliciosos podem ser injetados e executados no navegador da vítima. A correção aplica a codificação de contexto HTML na entrada usando Encode.forHtml antes de renderizá-la.

**Correção:** Escapar a entrada de usuário com org.owasp.encoder.Encode.forHtml antes de concatená-la ao HTML.

```diff
--- a/exemplos_dev/xss/01_vulneravel.java
+++ b/exemplos_dev/xss/01_vulneravel.java
@@ -6,5 +6,5 @@
     public void doGet(HttpServletRequest request, HttpServletResponse response) throws IOException {
         String nome = request.getParameter("nome");
-        String html = "<p>Ola " + nome + "</p>";
+        String html = "<p>Ola " + org.owasp.encoder.Encode.forHtml(nome) + "</p>";
         response.getWriter().println(html);
     }
```

