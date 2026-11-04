// Esperado: achado COOKIE001 (setSecure(false), addCookie na linha 8)
import javax.servlet.http.*;

public class SecureFalse {
    public void enviar(HttpServletResponse response) {
        Cookie c = new Cookie("sessao", "abc");
        c.setSecure(false);
        response.addCookie(c);
    }
}
