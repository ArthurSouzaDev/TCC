// Esperado: parcial, sem achado (algoritmo vem de parametro; nao e seguro)
import java.security.MessageDigest;

public class Parametro {
    public byte[] resumo(String senha, String alg) throws Exception {
        MessageDigest md = MessageDigest.getInstance(alg);
        return md.digest(senha.getBytes());
    }
}
