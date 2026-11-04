// Esperado: nenhum achado (valor passa por codificador HTML reconhecido)
import javax.servlet.http.*;
import java.io.*;

public class Escapado {
    public void doGet(HttpServletRequest request, HttpServletResponse response) throws IOException {
        String nome = request.getParameter("nome");
        String seguro = Encode.forHtml(nome);
        PrintWriter out = response.getWriter();
        out.println("<p>Ola " + seguro + "</p>");
    }
}
