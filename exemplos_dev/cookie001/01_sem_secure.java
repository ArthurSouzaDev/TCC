// Esperado: achado COOKIE001 (addCookie na linha 8 sem setSecure(true); cookie criado na linha 6)
import javax.servlet.http.*;

public class SemSecure {
    public void enviar(HttpServletResponse response) {
        Cookie c = new Cookie("sessao", "abc");
        c.setHttpOnly(true);
        response.addCookie(c);
    }
}
