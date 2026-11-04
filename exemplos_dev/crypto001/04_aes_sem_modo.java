// Esperado: achado CRYPTO001 (AES sem modo = ECB por padrao, linha 7)
import javax.crypto.Cipher;

public class AesSemModo {
    public Cipher cifra() throws Exception {
        String t = "AES";
        Cipher c = Cipher.getInstance(t);
        return c;
    }
}
