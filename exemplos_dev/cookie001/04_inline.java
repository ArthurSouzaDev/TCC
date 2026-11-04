// Esperado: achado COOKIE001 (cookie criado inline na linha 6)
import javax.servlet.http.*;

public class Inline {
    public void enviar(HttpServletResponse response) {
        response.addCookie(new Cookie("a", "b"));
    }
}
