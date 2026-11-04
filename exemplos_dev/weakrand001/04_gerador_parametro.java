// Esperado: parcial, sem achado (gerador vem de parametro; nao e seguro)
import java.util.Random;

public class GeradorParametro {
    public int sorteio(Random r) {
        int n = r.nextInt();
        return n;
    }
}
