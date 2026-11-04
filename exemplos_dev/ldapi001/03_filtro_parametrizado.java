// Esperado: nenhum achado, concluido (valor externo so no vetor de argumentos do filtro parametrizado)
import javax.servlet.http.*;
import javax.naming.directory.*;

public class Parametrizado {
    public void buscar(HttpServletRequest request, DirContext ctx) throws Exception {
        String user = request.getParameter("user");
        Object[] args = {user};
        ctx.search("ou=users,dc=exemplo", "(uid={0})", args, new SearchControls());
    }
}
