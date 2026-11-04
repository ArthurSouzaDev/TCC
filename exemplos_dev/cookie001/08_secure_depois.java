// Esperado: parcial, sem achado (setSecure depois de addCookie: depende do conteiner)
import javax.servlet.http.*;

public class SecureDepois {
    public void enviar(HttpServletResponse response) {
        Cookie c = new Cookie("sessao", "abc");
        response.addCookie(c);
        c.setSecure(true);
    }
}
