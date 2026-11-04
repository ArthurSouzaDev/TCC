// Esperado: sem achado (a variavel contaminada e redefinida com constante antes do destino)
import javax.servlet.http.*;
import java.sql.*;

public class Redefinido {
    public void buscar(HttpServletRequest request, Statement stmt) throws SQLException {
        String id = request.getParameter("id");
        id = "1";
        String sql = "SELECT * FROM users WHERE id = '" + id + "'";
        stmt.executeQuery(sql);
    }
}
