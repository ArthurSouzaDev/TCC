package com.example.vulnapp.service;

import javax.naming.NamingEnumeration;
import javax.naming.directory.DirContext;
import javax.naming.directory.SearchControls;
import javax.naming.directory.SearchResult;
import javax.servlet.http.HttpServletRequest;

public class DirectoryService {

    // LDAPI001 (CWE-90): LDAP Injection
    public NamingEnumeration<SearchResult> findEmployeeByUid(HttpServletRequest request, DirContext ctx) throws Exception {
        String uid = request.getParameter("uid");
        String searchFilter = "(uid=" + uid + ")";
        SearchControls controls = new SearchControls();
        return ctx.search("ou=users,dc=example,dc=com", searchFilter, controls);
    }
}

