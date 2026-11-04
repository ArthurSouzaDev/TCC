// Esperado: analise parcial (valor vem de metodo auxiliar desconhecido)
import javax.servlet.http.*;
import java.sql.*;

public class MetodoAuxiliar {
    public void buscar(HttpServletRequest request, Statement stmt) throws SQLException {
        String id = limpar(request.getParameter("id"));
        String sql = "SELECT * FROM users WHERE id = '" + id + "'";
        stmt.executeQuery(sql);
    }

    private String limpar(String s) {
        return s;
    }
}
