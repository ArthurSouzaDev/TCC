// Demonstracao: construcao nao suportada (if). Esperado: estado parcial, sem achado. NAO significa seguro.
import javax.servlet.http.*;
import java.sql.*;

public class NaoSuportadoIf {
    public void buscar(HttpServletRequest request, Statement stmt) throws SQLException {
        String id = request.getParameter("id");
        String sql = "SELECT * FROM users";
        if (id != null) {
            sql = "SELECT * FROM users WHERE id = '" + id + "'";
        }
        stmt.executeQuery(sql);
    }
}
