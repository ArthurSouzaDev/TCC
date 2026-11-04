// Esperado: parcial, sem achado (setSecure dentro de if nao e analisado; nao e seguro)
import javax.servlet.http.*;

public class SecureEmIf {
    public void enviar(HttpServletResponse response, boolean https) {
        Cookie c = new Cookie("sessao", "abc");
        if (https) {
            c.setSecure(true);
        }
        response.addCookie(c);
    }
}
