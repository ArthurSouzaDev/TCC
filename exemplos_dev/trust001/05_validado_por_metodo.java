// Esperado: parcial, sem achado (valor passa por metodo desconhecido; nao e seguro)
import javax.servlet.http.*;

public class Validado {
    public void guardar(HttpServletRequest request) {
        String v = Integer.toString(Integer.parseInt(request.getParameter("v")));
        request.getSession().setAttribute("v", v);
    }
}
