// Esperado: parcial, sem achado (transformacao vem de parametro; nao e seguro)
import javax.crypto.Cipher;

public class TransformacaoParametro {
    public Cipher cifra(String transformacao) throws Exception {
        Cipher c = Cipher.getInstance(transformacao);
        return c;
    }
}
