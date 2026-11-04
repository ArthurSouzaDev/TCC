// Esperado: parcial, sem achado (cookie vem de parametro; origem desconhecida)
import javax.servlet.http.*;

public class CookieParametro {
    public void enviar(HttpServletResponse response, Cookie c) {
        response.addCookie(c);
    }
}
