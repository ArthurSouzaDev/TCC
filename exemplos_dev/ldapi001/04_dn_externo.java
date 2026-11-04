// Esperado: achado LDAPI001 (nome base com valor externo, linha 7)
import javax.servlet.http.*;
import javax.naming.directory.*;

public class DnExterno {
    public void buscar(HttpServletRequest request, DirContext ctx) throws Exception {
        ctx.search("ou=" + request.getParameter("ou"), "(objectClass=*)", new SearchControls());
    }
}
