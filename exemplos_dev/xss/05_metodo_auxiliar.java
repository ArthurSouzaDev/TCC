// Esperado: analise parcial (valor vem de metodo auxiliar desconhecido)
import javax.servlet.http.*;
import java.io.*;

public class MetodoAuxiliar {
    public void doGet(HttpServletRequest request, HttpServletResponse response) throws IOException {
        String nome = limpar(request.getParameter("nome"));
        response.getWriter().write("<p>Ola " + nome + "</p>");
    }

    private String limpar(String s) {
        return s;
    }
}
