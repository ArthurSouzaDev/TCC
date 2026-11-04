// Esperado: nenhum achado, concluido (if sem relacao com hash nao torna parcial)
public class SemDigest {
    public int dobro(int x) {
        if (x > 3) {
            x = x + 1;
        }
        return x * 2;
    }
}
