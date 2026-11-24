package com.example.vulnapp.service;

import javax.servlet.http.HttpServletRequest;
import javax.xml.xpath.XPath;
import javax.xml.xpath.XPathFactory;
import org.w3c.dom.Document;

public class XmlConfigService {

    // XPATH001 (CWE-643): XPath Injection
    public String getSecretRole(HttpServletRequest request, Document configDoc) throws Exception {
        String username = request.getParameter("user");
        String password = request.getParameter("pass");
        XPath xpath = XPathFactory.newInstance().newXPath();
        String queryExpr = "/users/user[@name='" + username + "' and @password='" + password + "']/role/text()";
        return xpath.evaluate(queryExpr, configDoc);
    }
}

