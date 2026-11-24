package com.example.vulnapp.controller;

import java.io.File;
import java.io.FileInputStream;
import java.io.IOException;
import javax.servlet.http.HttpServlet;
import javax.servlet.http.HttpServletRequest;

public class DocumentController extends HttpServlet {

    // PATH001 (CWE-22): Path Traversal
    public FileInputStream downloadReport(HttpServletRequest request) throws IOException {
        String reportName = request.getParameter("file");
        File reportFile = new File("/var/www/uploads/" + reportName);
        return new FileInputStream(reportFile);
    }
}

