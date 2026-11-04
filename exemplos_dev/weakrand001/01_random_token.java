// Esperado: achado WEAKRAND001 (new Random, linha 6)
import java.util.Random;

public class RandomToken {
    public String token() {
        Random r = new Random();
        return Long.toHexString(r.nextLong());
    }
}
