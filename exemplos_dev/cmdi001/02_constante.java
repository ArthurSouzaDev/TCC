// Esperado: nenhum achado, concluido (comando constante)
import javax.servlet.http.*;

public class Constante {
    public void rodar(HttpServletRequest request) throws Exception {
        String ignorado = request.getParameter("x");
        Runtime.getRuntime().exec("ls -l");
    }
}
