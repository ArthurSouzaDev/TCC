// Esperado: nenhum achado, concluido (caminho constante)
import javax.servlet.http.*;
import java.io.*;

public class Constante {
    public void ler(HttpServletRequest request) throws Exception {
        String ignorado = request.getParameter("arq");
        File f = new File("/var/dados/relatorio.txt");
    }
}
