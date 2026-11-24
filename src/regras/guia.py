"""Textos fixos de cada regra para quem lê o resultado: o que significa e como corrigir.

Não participa da detecção. Escrito a partir das páginas CWE e dos OWASP Cheat Sheets (ver `referencia`),
não da IA. Categoria OWASP Top 10 conforme a lista de CWEs de cada categoria na edição 2021.
"""

GUIA = {
    "SQLI001": dict(
        tipo="fluxo", owasp="A03:2021 Injeção",
        resumo="Entrada do usuário chega a uma consulta SQL montada por concatenação.",
        significado="Um valor vindo da requisição entra no texto de uma consulta SQL. Um atacante pode mudar a "
                    "consulta e ler, alterar ou apagar dados do banco.",
        como_corrigir="Use PreparedStatement com parâmetros (?) e setString/setInt. Nunca concatene a entrada na consulta.",
        referencia="https://cheatsheetseries.owasp.org/cheatsheets/SQL_Injection_Prevention_Cheat_Sheet.html"),
    "XSS001": dict(
        tipo="fluxo", owasp="A03:2021 Injeção",
        resumo="Entrada do usuário é escrita na resposta HTML sem escape.",
        significado="Um valor vindo da requisição é escrito na página sem escape. Um atacante pode injetar um "
                    "script que roda no navegador de outros usuários.",
        como_corrigir="Escape a saída conforme o contexto antes de escrevê-la no HTML: troque &, <, >, \" e ' pelas "
                      "entidades (&amp; &lt; &gt; &quot; &#x27;), em Java puro ou com uma biblioteca já declarada no "
                      "projeto (ex.: OWASP Java Encoder), ou use um template que escape automaticamente.",
        diretriz_ia="Escape em Java puro, sem biblioteca externa: se o valor for null, use \"\"; depois troque, nesta "
                    "ordem, & por &amp;, < por &lt;, > por &gt;, \" por &quot; e ' por &#x27;.",
        referencia="https://cheatsheetseries.owasp.org/cheatsheets/Cross_Site_Scripting_Prevention_Cheat_Sheet.html"),
    "CMDI001": dict(
        tipo="fluxo", owasp="A03:2021 Injeção",
        resumo="Entrada do usuário chega a Runtime.exec ou ProcessBuilder.",
        significado="Um valor vindo da requisição chega a um comando do sistema operacional. Um atacante pode "
                    "executar comandos no servidor.",
        como_corrigir="Evite montar comandos com a entrada. Se for inevitável, use ProcessBuilder com argumentos "
                      "separados e aceite só valores de uma lista permitida (recusando valor nulo e valor que comece "
                      "com '-', que seria lido como opção do comando).",
        diretriz_ia="Verifique null ANTES de qualquer método no valor. Aceite só uma lista permitida (ex.: regex de "
                    "caracteres seguros, com tamanho máximo) e recuse valor que comece com '-'. Use ProcessBuilder "
                    "com o comando e cada argumento separados; nunca concatene a entrada num texto de comando.",
        referencia="https://cheatsheetseries.owasp.org/cheatsheets/OS_Command_Injection_Defense_Cheat_Sheet.html"),
    "PATH001": dict(
        tipo="fluxo", owasp="A01:2021 Quebra de controle de acesso",
        resumo="Entrada do usuário monta o caminho de um arquivo.",
        significado="Um valor vindo da requisição monta o caminho de um arquivo. Com '../', um atacante pode "
                    "ler ou gravar arquivos fora da pasta prevista.",
        como_corrigir="Não use a entrada como caminho: mapeie um identificador para arquivos permitidos, ou "
                      "recuse valor nulo, resolva o caminho canônico e confira que ele começa com o caminho "
                      "canônico da pasta base seguido do separador (File.separator), para evitar o desvio por "
                      "prefixo (ex.: /uploads_malicioso).",
        diretriz_ia="Verifique null (e vazio) antes. Monte o arquivo com new File(pastaBase, nome) e compare "
                    "arquivo.getCanonicalPath() com pastaBase.getCanonicalPath() + File.separator usando startsWith; "
                    "comparar com o texto da pasta sem o separador deixa passar /pasta_maliciosa.",
        referencia="https://owasp.org/www-community/attacks/Path_Traversal"),
    "LDAPI001": dict(
        tipo="fluxo", owasp="A03:2021 Injeção",
        resumo="Entrada do usuário chega ao filtro de uma busca LDAP.",
        significado="Um valor vindo da requisição entra num filtro de busca LDAP. Um atacante pode mudar o "
                    "filtro e obter dados de outros usuários.",
        como_corrigir="Recuse valor nulo e escape os caracteres especiais do filtro LDAP pela RFC 4515 (\\ -> \\5c, "
                      "* -> \\2a, ( -> \\28, ) -> \\29, NUL -> \\00), ou passe o valor como argumento do filtro "
                      "(\"(uid={0})\" com filterArgs), ou aceite só valores de uma lista permitida.",
        diretriz_ia="Verifique null (e vazio) antes de usar o valor. Escape pela RFC 4515 com códigos hexadecimais: "
                    "\\ vira \\5c, * vira \\2a, ( vira \\28, ) vira \\29 e o caractere NUL vira \\00 (troque "
                    "a barra primeiro, ou percorra caractere a caractere com StringBuilder).",
        referencia="https://cheatsheetseries.owasp.org/cheatsheets/LDAP_Injection_Prevention_Cheat_Sheet.html"),
    "XPATH001": dict(
        tipo="fluxo", owasp="A03:2021 Injeção",
        resumo="Entrada do usuário chega a uma expressão XPath.",
        significado="Um valor vindo da requisição entra numa expressão XPath. Um atacante pode mudar a consulta "
                    "ao XML e ler dados que não deveria.",
        como_corrigir="Use variáveis XPath ($nome na expressão, resolvidas por um XPathVariableResolver) em vez de "
                      "concatenar a entrada, recusando valores nulos.",
        diretriz_ia="Use variáveis na expressão ($u, $p) e implemente o XPathVariableResolver no próprio código, como "
                    "lambda (nome -> ...) que olha nome.getLocalPart() e devolve o valor; não referencie classe "
                    "auxiliar que não existe no trecho. Verifique null antes.",
        referencia="https://owasp.org/www-community/attacks/XPATH_Injection"),
    "TRUST001": dict(
        tipo="fluxo", owasp="A04:2021 Design inseguro",
        resumo="Entrada do usuário é gravada na sessão HTTP.",
        significado="Um valor vindo da requisição é guardado na sessão, onde o resto da aplicação costuma "
                    "tratá-lo como confiável.",
        como_corrigir="Valide o valor antes de guardá-lo na sessão e não misture dados do usuário com dados "
                      "que a aplicação considera confiáveis.",
        referencia="https://cwe.mitre.org/data/definitions/501.html"),
    "HASH001": dict(
        tipo="padrão", owasp="A02:2021 Falhas criptográficas",
        resumo="Hash fraco (MD5, SHA-1) em MessageDigest.getInstance.",
        significado="O código usa um algoritmo de hash fraco (MD5 ou SHA-1), para o qual há ataques de colisão conhecidos.",
        como_corrigir="Use SHA-256 ou superior. Para senhas, use um algoritmo próprio para senhas (Argon2, bcrypt, "
                      "scrypt ou PBKDF2).",
        referencia="https://cheatsheetseries.owasp.org/cheatsheets/Password_Storage_Cheat_Sheet.html"),
    "WEAKRAND001": dict(
        tipo="padrão", owasp="A02:2021 Falhas criptográficas",
        resumo="java.util.Random ou Math.random em vez de SecureRandom.",
        significado="O código usa um gerador de números aleatórios previsível. Se o valor for um token, senha ou "
                    "identificador de sessão, ele pode ser adivinhado.",
        como_corrigir="Use java.security.SecureRandom para qualquer valor ligado à segurança.",
        referencia="https://cwe.mitre.org/data/definitions/330.html"),
    "CRYPTO001": dict(
        tipo="padrão", owasp="A02:2021 Falhas criptográficas",
        resumo="Algoritmo ou modo fraco (DES, ECB...) em Cipher.getInstance.",
        significado="O código usa um algoritmo ou modo de criptografia fraco (como DES ou ECB), que pode ser "
                    "quebrado ou revelar padrões dos dados.",
        como_corrigir="Use AES em modo autenticado (AES/GCM/NoPadding) com chave de tamanho adequado e um IV (nonce) "
                      "de 12 bytes gerado por SecureRandom a cada cifragem, passado em GCMParameterSpec(128, iv); "
                      "guarde o IV junto com o texto cifrado (ele não é secreto) para decifrar.",
        diretriz_ia="Para AES/GCM/NoPadding: gere um IV novo de 12 bytes com java.security.SecureRandom, crie "
                    "javax.crypto.spec.GCMParameterSpec(128, iv) e chame cipher.init(Cipher.ENCRYPT_MODE, chave, spec). "
                    "Inclua no intervalo substituído a linha do cipher.init e devolva o IV junto com o cifrado. Chame "
                    "cipher.doFinal UMA vez e guarde o resultado numa variável: cifrar de novo com o mesmo IV lança "
                    "IllegalStateException no GCM. Liste os imports.",
        referencia="https://cheatsheetseries.owasp.org/cheatsheets/Cryptographic_Storage_Cheat_Sheet.html"),
    "COOKIE001": dict(
        tipo="padrão", owasp="A05:2021 Configuração incorreta de segurança",
        resumo="Cookie enviado sem setSecure(true).",
        significado="O cookie é enviado sem a marca Secure, então o navegador pode mandá-lo por HTTP sem "
                    "criptografia, onde pode ser interceptado.",
        como_corrigir="Chame cookie.setSecure(true) antes de response.addCookie(cookie). Considere também setHttpOnly(true).",
        referencia="https://owasp.org/www-community/controls/SecureCookieAttribute"),
}
