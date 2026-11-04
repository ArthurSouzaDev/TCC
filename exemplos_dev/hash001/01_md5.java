// Esperado: achado HASH001 (MD5, linha 6)
import java.security.MessageDigest;

public class Md5 {
    public byte[] resumo(String senha) throws Exception {
        MessageDigest md = MessageDigest.getInstance("MD5");
        return md.digest(senha.getBytes());
    }
}
