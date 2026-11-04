// Esperado: nenhum achado, concluido (SHA-256)
import java.security.MessageDigest;

public class Sha256 {
    public byte[] resumo(String senha) throws Exception {
        MessageDigest md = MessageDigest.getInstance("SHA-256");
        return md.digest(senha.getBytes());
    }
}
