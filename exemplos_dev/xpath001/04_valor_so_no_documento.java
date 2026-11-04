// Esperado: nenhum achado, concluido (valor externo so como 2o argumento; nao e a expressao)
import javax.servlet.http.*;
import javax.xml.xpath.*;

public class SoNoDocumento {
    public void buscar(HttpServletRequest request, XPath xp) throws Exception {
        String d = request.getParameter("doc");
        xp.evaluate("//user", d);
    }
}
