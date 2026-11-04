// Esperado: nenhum achado, concluido (filtro e nome constantes)
import javax.servlet.http.*;
import javax.naming.directory.*;

public class Constante {
    public void buscar(HttpServletRequest request, DirContext ctx) throws Exception {
        String ignorado = request.getParameter("user");
        ctx.search("ou=users,dc=exemplo", "(objectClass=person)", new SearchControls());
    }
}
