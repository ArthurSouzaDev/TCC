// Esperado: nenhum achado (variavel redefinida com constante antes da escrita)
import javax.servlet.http.*;
import java.io.*;

public class Redefinido {
    public void doGet(HttpServletRequest request, HttpServletResponse response) throws IOException {
        String nome = request.getParameter("nome");
        nome = "visitante";
        PrintWriter out = response.getWriter();
        out.print("<p>Ola " + nome + "</p>");
    }
}
