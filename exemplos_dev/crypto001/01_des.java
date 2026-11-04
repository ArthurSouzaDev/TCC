// Esperado: achado CRYPTO001 (DES, linha 6)
import javax.crypto.Cipher;

public class Des {
    public Cipher cifra() throws Exception {
        Cipher c = Cipher.getInstance("DES/CBC/PKCS5Padding");
        return c;
    }
}
