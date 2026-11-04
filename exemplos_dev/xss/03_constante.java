// Esperado: nenhum achado (so texto constante e escrito na resposta)
import javax.servlet.http.*;
import java.io.*;

public class Constante {
    public void doGet(HttpServletRequest request, HttpServletResponse response) throws IOException {
        String nome = request.getParameter("nome");
        response.getWriter().println("<p>Bem-vindo</p>");
        System.out.println(nome);
    }
}
