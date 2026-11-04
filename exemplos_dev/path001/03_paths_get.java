// Esperado: achado PATH001 (Paths.get com valor externo, linha 7)
import javax.servlet.http.*;
import java.nio.file.*;

public class PathsGet {
    public void ler(HttpServletRequest request) throws Exception {
        Path p = Paths.get("/var/dados", request.getParameter("arq"));
    }
}
