// Esperado: achado HASH001 (SHA-1 via variavel literal, linha 7)
import java.security.MessageDigest;

public class VariavelLiteral {
    public byte[] resumo(String senha) throws Exception {
        String alg = "SHA-1";
        MessageDigest md = MessageDigest.getInstance(alg);
        return md.digest(senha.getBytes());
    }
}
