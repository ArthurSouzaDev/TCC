// Esperado: parcial, sem achado (destino dentro de if nao e analisado; vulneravel de verdade mas fora do alcance)
import javax.servlet.http.*;
import java.io.*;

public class DestinoEmIf {
    public void ler(HttpServletRequest request, boolean b) throws Exception {
        String nome = request.getParameter("arq");
        if (b) {
            File f = new File(nome);
        }
    }
}
