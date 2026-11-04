// Esperado: parcial, sem achado (destino dentro de if nao e analisado)
import javax.servlet.http.*;
import javax.xml.xpath.*;

public class DentroDeIf {
    public void buscar(HttpServletRequest request, XPath xp, boolean b) throws Exception {
        String nome = request.getParameter("nome");
        if (b) {
            xp.evaluate("//u[n='" + nome + "']", nome);
        }
    }
}
