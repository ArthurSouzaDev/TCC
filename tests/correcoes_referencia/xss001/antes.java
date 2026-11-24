package com.example.vulnapp.controller;

import java.io.IOException;
import java.io.PrintWriter;
import java.sql.Connection;
import java.sql.ResultSet;
import java.sql.Statement;
import javax.servlet.http.HttpServlet;
import javax.servlet.http.HttpServletRequest;
import javax.servlet.http.HttpServletResponse;

public class UserController extends HttpServlet {

    // SQLI001 (CWE-89): SQL Injection
    public ResultSet getUserProfile(HttpServletRequest request, Connection conn) throws Exception {
        String userId = request.getParameter("id");
        String query = "SELECT id, username, email FROM users WHERE id = '" + userId + "'";
        Statement stmt = conn.createStatement();
        return stmt.executeQuery(query);
    }

    // XSS001 (CWE-79): Cross-Site Scripting (Reflected)
    public void renderProfileBanner(HttpServletRequest request, HttpServletResponse response) throws IOException {
        String displayName = request.getParameter("displayName");
        response.setContentType("text/html;charset=UTF-8");
        PrintWriter out = response.getWriter();
        out.println("<div class='banner'>Bem-vindo, " + displayName + "!</div>");
    }
}

