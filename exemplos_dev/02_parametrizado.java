// Esperado: sem achado (valor externo entra por setString, consulta constante)
import javax.servlet.http.*;
import java.sql.*;

public class Parametrizado {
    public void buscar(HttpServletRequest request, Connection conn) throws SQLException {
        String id = request.getParameter("id");
        PreparedStatement ps = conn.prepareStatement("SELECT * FROM users WHERE id = ?");
        ps.setString(1, id);
        ps.executeQuery();
    }
}
