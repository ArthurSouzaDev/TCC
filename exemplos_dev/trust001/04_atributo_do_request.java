// Esperado: nenhum achado, concluido (request.setAttribute nao e sessao)
import javax.servlet.http.*;

public class AtributoDoRequest {
    public void guardar(HttpServletRequest request) {
        String v = request.getParameter("v");
        request.setAttribute("v", v);
    }
}
