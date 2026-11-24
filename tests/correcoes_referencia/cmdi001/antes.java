package com.example.vulnapp.controller;

import java.io.IOException;
import javax.servlet.http.HttpServlet;
import javax.servlet.http.HttpServletRequest;

public class SystemController extends HttpServlet {

    // CMDI001 (CWE-78): OS Command Injection
    public Process pingServer(HttpServletRequest request) throws IOException {
        String targetHost = request.getParameter("host");
        return Runtime.getRuntime().exec("ping -c 1 " + targetHost);
    }
}

