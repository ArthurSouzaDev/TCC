// Esperado: sem achado (consulta constante, nenhuma fonte externa)
import java.sql.*;

public class Constante {
    public void listar(Statement stmt) throws SQLException {
        String sql = "SELECT * FROM users";
        stmt.executeQuery(sql);
    }
}
