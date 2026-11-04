// Esperado: achado XSS001 (fonte linha 7, destino linha 9)
import javax.servlet.http.*;
import java.io.*;

public class Refletido {
    public void doGet(HttpServletRequest request, HttpServletResponse response) throws IOException {
        String nome = request.getParameter("nome");
        String html = "<p>Ola " + nome + "</p>";
        response.getWriter().println(html);
    }
}
