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
        como_corrigir="Escape a saída conforme o contexto (ex.: Encode.forHtml do OWASP Java Encoder) ou use um "
                      "mecanismo de template que escape automaticamente.",
        referencia="https://cheatsheetseries.owasp.org/cheatsheets/Cross_Site_Scripting_Prevention_Cheat_Sheet.html"),
    "CMDI001": dict(
        tipo="fluxo", owasp="A03:2021 Injeção",
        resumo="Entrada do usuário chega a Runtime.exec ou ProcessBuilder.",
        significado="Um valor vindo da requisição chega a um comando do sistema operacional. Um atacante pode "
                    "executar comandos no servidor.",
        como_corrigir="Evite montar comandos com a entrada. Se for inevitável, use ProcessBuilder com argumentos "
                      "separados e aceite só valores de uma lista permitida.",
        referencia="https://cheatsheetseries.owasp.org/cheatsheets/OS_Command_Injection_Defense_Cheat_Sheet.html"),
    "PATH001": dict(
        tipo="fluxo", owasp="A01:2021 Quebra de controle de acesso",
        resumo="Entrada do usuário monta o caminho de um arquivo.",
        significado="Um valor vindo da requisição monta o caminho de um arquivo. Com '../', um atacante pode "
                    "ler ou gravar arquivos fora da pasta prevista.",
        como_corrigir="Não use a entrada como caminho: mapeie um identificador para arquivos permitidos, ou "
                      "normalize o caminho e confira que ele continua dentro da pasta base.",
        referencia="https://owasp.org/www-community/attacks/Path_Traversal"),
    "LDAPI001": dict(
        tipo="fluxo", owasp="A03:2021 Injeção",
        resumo="Entrada do usuário chega ao filtro de uma busca LDAP.",
        significado="Um valor vindo da requisição entra num filtro de busca LDAP. Um atacante pode mudar o "
                    "filtro e obter dados de outros usuários.",
        como_corrigir="Escape os caracteres especiais de filtro LDAP na entrada ou aceite só valores de uma lista permitida.",
        referencia="https://cheatsheetseries.owasp.org/cheatsheets/LDAP_Injection_Prevention_Cheat_Sheet.html"),
    "XPATH001": dict(
        tipo="fluxo", owasp="A03:2021 Injeção",
        resumo="Entrada do usuário chega a uma expressão XPath.",
        significado="Um valor vindo da requisição entra numa expressão XPath. Um atacante pode mudar a consulta "
                    "ao XML e ler dados que não deveria.",
        como_corrigir="Use variáveis XPath (XPathVariableResolver) em vez de concatenar a entrada, ou valide a entrada.",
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
        como_corrigir="Use AES em modo autenticado (AES/GCM/NoPadding) com chave de tamanho adequado.",
        referencia="https://cheatsheetseries.owasp.org/cheatsheets/Cryptographic_Storage_Cheat_Sheet.html"),
    "COOKIE001": dict(
        tipo="padrão", owasp="A05:2021 Configuração incorreta de segurança",
        resumo="Cookie enviado sem setSecure(true).",
        significado="O cookie é enviado sem a marca Secure, então o navegador pode mandá-lo por HTTP sem "
                    "criptografia, onde pode ser interceptado.",
        como_corrigir="Chame cookie.setSecure(true) antes de response.addCookie(cookie). Considere também setHttpOnly(true).",
        referencia="https://owasp.org/www-community/controls/SecureCookieAttribute"),
}
