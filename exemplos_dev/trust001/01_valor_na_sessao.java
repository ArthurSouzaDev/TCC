// Esperado: achado TRUST001 (fonte linha 7, destino linha 8)
import javax.servlet.http.*;

public class ValorNaSessao {
    public void guardar(HttpServletRequest request) {
        HttpSession s = request.getSession();
        String papel = request.getParameter("papel");
        s.setAttribute("papel", papel);
    }
}
