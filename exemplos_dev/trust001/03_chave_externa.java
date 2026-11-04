// Esperado: achado TRUST001 (chave controlada pelo usuario, putValue na linha 6)
import javax.servlet.http.*;

public class ChaveExterna {
    public void guardar(HttpServletRequest request) {
        request.getSession().putValue(request.getParameter("k"), "1");
    }
}
