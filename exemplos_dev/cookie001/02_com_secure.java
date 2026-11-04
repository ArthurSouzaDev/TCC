// Esperado: nenhum achado, concluido (setSecure(true) antes de addCookie)
import javax.servlet.http.*;

public class ComSecure {
    public void enviar(HttpServletResponse response) {
        Cookie c = new Cookie("sessao", "abc");
        c.setSecure(true);
        response.addCookie(c);
    }
}
