// Esperado: achado HASH001 (MD5 dentro de if, linha 7; chamadas em construcoes sao vistas sem fluxo)
import java.security.MessageDigest;

public class DentroDeIf {
    public byte[] resumo(String senha, boolean legado) throws Exception {
        if (legado) {
            MessageDigest md = MessageDigest.getInstance("MD5");
            return md.digest(senha.getBytes());
        }
        return null;
    }
}
