// Esperado: parcial, sem achado (cookie passado a metodo auxiliar; nao e seguro)
import javax.servlet.http.*;

public class Auxiliar {
    public void enviar(HttpServletResponse response) {
        Cookie c = new Cookie("sessao", "abc");
        endurecer(c);
        response.addCookie(c);
    }

    private void endurecer(Cookie c) {
        c.setSecure(true);
    }
}
