// Esperado: nenhum achado, concluido (expressao constante)
import javax.servlet.http.*;
import javax.xml.xpath.*;

public class Constante {
    public void buscar(HttpServletRequest request, XPath xp, Object doc) throws Exception {
        String ignorado = request.getParameter("nome");
        xp.evaluate("//user", doc);
    }
}
