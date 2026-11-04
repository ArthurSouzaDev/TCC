// Esperado: achado CMDI001 (ProcessBuilder na linha 7 recebe valor externo da linha 6)
import javax.servlet.http.*;

public class Pb {
    public void rodar(HttpServletRequest request) throws Exception {
        String arq = request.getHeader("X-Arquivo");
        ProcessBuilder pb = new ProcessBuilder("cat", arq);
        pb.start();
    }
}
