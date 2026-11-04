// Esperado: achado CMDI001 (fonte linha 6, destino linha 8)
import javax.servlet.http.*;

public class ExecConcatenado {
    public void rodar(HttpServletRequest request) throws Exception {
        String host = request.getParameter("host");
        String cmd = "ping -c 1 " + host;
        Runtime.getRuntime().exec(cmd);
    }
}
