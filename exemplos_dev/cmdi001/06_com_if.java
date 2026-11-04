// Esperado: parcial, sem achado (if nao e analisado; vulneravel de verdade mas fora do alcance)
import javax.servlet.http.*;

public class ComIf {
    public void rodar(HttpServletRequest request, boolean flag) throws Exception {
        String cmd = "echo oi";
        if (flag) {
            cmd = request.getParameter("c");
        }
        Runtime.getRuntime().exec(cmd);
    }
}
