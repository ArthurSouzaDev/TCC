// Esperado: achado CMDI001 (array com valor externo, exec na linha 7)
import javax.servlet.http.*;

public class ComArray {
    public void rodar(HttpServletRequest request) throws Exception {
        String p = request.getParameter("p");
        String[] args = {"sh", "-c", "echo " + p};
        Runtime.getRuntime().exec(args);
    }
}
