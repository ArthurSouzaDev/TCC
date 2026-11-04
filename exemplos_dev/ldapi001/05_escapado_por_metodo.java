// Esperado: parcial, sem achado (valor passa por metodo desconhecido; nao e seguro)
import javax.servlet.http.*;
import javax.naming.directory.*;

public class Escapado {
    public void buscar(HttpServletRequest request, DirContext ctx) throws Exception {
        String user = escapar(request.getParameter("user"));
        ctx.search("ou=users", "(uid=" + user + ")", new SearchControls());
    }

    private String escapar(String s) {
        return s.replace("*", "");
    }
}
