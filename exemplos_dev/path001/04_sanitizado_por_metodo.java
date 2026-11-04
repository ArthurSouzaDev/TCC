// Esperado: achado PATH001 na linha 8 (new File com valor externo, mesmo usado so para getName: possivel FP declarado) e parcial (linha 9 recebe valor de metodo desconhecido)
import javax.servlet.http.*;
import java.io.*;

public class Sanitizado {
    public void ler(HttpServletRequest request) throws Exception {
        String nome = request.getParameter("arq");
        String limpo = new File(nome).getName();
        File f = new File("/var/dados", limpo);
    }
}
