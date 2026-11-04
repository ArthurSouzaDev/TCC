// Esperado: achado XPATH001 (compile com valor externo, linha 7)
import javax.servlet.http.*;
import javax.xml.xpath.*;

public class Compile {
    public void buscar(HttpServletRequest request, XPath xp) throws Exception {
        XPathExpression e = xp.compile("//user[@id='" + request.getParameter("id") + "']");
    }
}
