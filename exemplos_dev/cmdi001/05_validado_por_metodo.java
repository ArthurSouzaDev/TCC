// Esperado: parcial, sem achado (valor passa por metodo desconhecido; nao e seguro)
import javax.servlet.http.*;

public class Validado {
    public void rodar(HttpServletRequest request) throws Exception {
        String p = request.getParameter("p");
        String limpo = escapar(p);
        Runtime.getRuntime().exec("echo " + limpo);
    }

    private String escapar(String s) {
        return s.replaceAll("[^a-z]", "");
    }
}
