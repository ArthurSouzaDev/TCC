// Esperado: achado CRYPTO001 (AES em modo ECB, linha 6)
import javax.crypto.Cipher;

public class AesEcb {
    public Cipher cifra() throws Exception {
        Cipher c = Cipher.getInstance("AES/ECB/PKCS5Padding");
        return c;
    }
}
