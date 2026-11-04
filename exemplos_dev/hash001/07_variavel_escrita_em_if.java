// Esperado: parcial, sem achado (o algoritmo depende de um if que nao e analisado; nao e seguro)
import java.security.MessageDigest;

public class VariavelEscritaEmIf {
    public byte[] resumo(String senha, boolean legado) throws Exception {
        String alg = "SHA-256";
        if (legado) {
            alg = "MD5";
        }
        MessageDigest md = MessageDigest.getInstance(alg);
        return md.digest(senha.getBytes());
    }
}
