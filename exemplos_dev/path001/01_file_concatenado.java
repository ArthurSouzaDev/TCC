// Esperado: achado PATH001 (fonte linha 7, destino linha 9)
import javax.servlet.http.*;
import java.io.*;

public class FileConcatenado {
    public void ler(HttpServletRequest request) throws Exception {
        String nome = request.getParameter("arq");
        String caminho = "/var/dados/" + nome;
        FileInputStream in = new FileInputStream(caminho);
    }
}
