// Esperado: nenhum achado, concluido (SecureRandom)
import java.security.SecureRandom;

public class Seguro {
    public byte[] token() {
        SecureRandom r = new SecureRandom();
        byte[] b = new byte[16];
        r.nextBytes(b);
        return b;
    }
}
