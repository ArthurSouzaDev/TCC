// Esperado: achado XPATH001 (fonte linha 7, destino linha 9)
import javax.servlet.http.*;
import javax.xml.xpath.*;

public class EvaluateConcatenado {
    public void buscar(HttpServletRequest request, XPath xp, Object doc) throws Exception {
        String nome = request.getParameter("nome");
        String expr = "//user[name/text()='" + nome + "']";
        xp.evaluate(expr, doc);
    }
}
