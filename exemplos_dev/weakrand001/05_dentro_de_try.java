// Esperado: achado WEAKRAND001 (new Random dentro de catch, linha 9)
import java.util.Random;

public class DentroDeCatch {
    public long f() {
        try {
            return 1;
        } catch (Exception e) {
            Random r = new Random();
            return r.nextLong();
        }
    }
}
