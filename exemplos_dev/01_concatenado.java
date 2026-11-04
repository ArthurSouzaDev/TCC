// Esperado: achado SQLI001 (fonte linha 7, destino linha 9)
import javax.servlet.http.*;
import java.sql.*;

public class Concatenado {
    public void buscar(HttpServletRequest request, Statement stmt) throws SQLException {
        String id = request.getParameter("id");
        String sql = "SELECT * FROM users WHERE id = '" + id + "'";
        stmt.executeQuery(sql);
    }
}
