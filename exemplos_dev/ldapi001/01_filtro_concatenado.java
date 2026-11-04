// Esperado: achado LDAPI001 (fonte linha 7, destino linha 9)
import javax.servlet.http.*;
import javax.naming.directory.*;

public class FiltroConcatenado {
    public void buscar(HttpServletRequest request, DirContext ctx) throws Exception {
        String user = request.getParameter("user");
        String filtro = "(&(uid=" + user + ")(objectClass=person))";
        ctx.search("ou=users,dc=exemplo", filtro, new SearchControls());
    }
}
