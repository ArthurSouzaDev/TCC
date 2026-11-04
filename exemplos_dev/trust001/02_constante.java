// Esperado: nenhum achado, concluido (gravacao constante na sessao)
import javax.servlet.http.*;

public class Constante {
    public void guardar(HttpServletRequest request) {
        String ignorado = request.getParameter("papel");
        request.getSession().setAttribute("papel", "usuario");
    }
}
