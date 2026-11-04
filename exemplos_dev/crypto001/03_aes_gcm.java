// Esperado: nenhum achado, concluido (AES/GCM)
import javax.crypto.Cipher;

public class AesGcm {
    public Cipher cifra() throws Exception {
        Cipher c = Cipher.getInstance("AES/GCM/NoPadding");
        return c;
    }
}
