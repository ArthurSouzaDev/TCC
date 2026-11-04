from pathlib import Path

from src.regras import REGRAS
from src.scanner import analisar_codigo

EX = Path(__file__).resolve().parent.parent / "exemplos_dev" / "xss"


def rodar(nome, regras=("XSS001",)):
    return analisar_codigo((EX / nome).read_text(encoding="utf-8"), nome, list(regras))


def corpo(*linhas, extra=""):
    """Método doGet com as linhas dadas; `extra` vai depois do método."""
    miolo = "\n".join(f"        {l}" for l in linhas)
    return ("import javax.servlet.http.*;\nimport java.io.*;\npublic class T {\n"
            "    public void doGet(HttpServletRequest request, HttpServletResponse response) throws IOException {\n"
            f"{miolo}\n    }}\n{extra}}}\n")


def achados(codigo, regras=("XSS001",)):
    return analisar_codigo(codigo, "T.java", list(regras))


def test_regra_registrada():
    r = REGRAS["XSS001"]
    assert (r.cwe, r.versao) == (79, "0.1.0")


def test_vulneravel_gera_achado():
    r = rodar("01_vulneravel.java")
    assert r.estado == "concluido"
    assert len(r.achados) == 1
    a = r.achados[0]
    assert (a.id, a.regra, a.cwe) == ("F-0001", "XSS001", 79)
    assert a.linhas == [7, 8, 9]
    assert "getParameter" in a.fonte and "println" in a.destino


def test_escapado_nao_gera_achado():
    r = rodar("02_escapado.java")
    assert r.estado == "concluido" and r.achados == []


def test_constante_nao_gera_achado():
    r = rodar("03_constante.java")
    assert r.estado == "concluido" and r.achados == []


def test_redefinido_limpa_a_marca():
    r = rodar("04_redefinido.java")
    assert r.estado == "concluido" and r.achados == []


def test_metodo_auxiliar_e_parcial_nao_seguro():
    r = rodar("05_metodo_auxiliar.java")
    assert r.estado == "parcial" and r.achados == []
    assert any("não pôde ser determinada" in l.motivo for l in r.limitacoes)


def test_escritor_em_variavel_e_formato():
    r = achados(corpo(
        'String q = request.getHeader("X");',
        "PrintWriter out = response.getWriter();",
        'out.printf("<b>%s</b>", q);',
    ))
    assert len(r.achados) == 1 and r.estado == "concluido"


def test_nao_sinaliza_system_out_nem_stringbuilder():
    r = achados(corpo(
        'String q = request.getParameter("q");',
        "System.out.println(q);",
        "StringBuilder sb = new StringBuilder();",
        "sb.append(q);",
    ))
    assert r.achados == [] and r.estado == "concluido"


def test_escritor_reatribuido_nao_e_reconhecido():
    r = achados(corpo(
        'String q = request.getParameter("q");',
        "PrintWriter out = response.getWriter();",
        "out = outro;",
        "out.println(q);",
    ))
    assert r.achados == []


def test_codificador_de_outro_contexto_nao_e_sanitizador():
    # forJavaScript não é reconhecido: o resultado é chamada desconhecida (parcial), nunca "seguro"
    r = achados(corpo(
        'String q = request.getParameter("q");',
        "String s = Encode.forJavaScript(q);",
        "response.getWriter().println(s);",
    ))
    assert r.achados == [] and r.estado == "parcial"


def test_concatenar_valor_externo_com_sanitizado_continua_achado():
    r = achados(corpo(
        'String q = request.getParameter("q");',
        "String s = Encode.forHtml(q);",
        'response.getWriter().println(s + q);',
    ))
    assert len(r.achados) == 1


def test_if_torna_parcial():
    r = achados(corpo(
        'String q = request.getParameter("q");',
        'if (q == null) { q = "x"; }',
        "response.getWriter().println(q);",
    ))
    assert r.estado == "parcial" and r.achados == []


def test_sanitizador_de_xss_nao_limpa_valor_para_sqli():
    codigo = ("import javax.servlet.http.*;\nimport java.sql.*;\npublic class T {\n"
              "    public void m(HttpServletRequest request, Statement stmt) throws Exception {\n"
              '        String q = request.getParameter("q");\n'
              "        String s = Encode.forHtml(q);\n"
              '        stmt.executeQuery("SELECT " + q);\n'
              '        stmt.executeQuery("SELECT " + s);\n'
              "    }\n}\n")
    r = achados(codigo, regras=("SQLI001", "XSS001"))
    # a consulta com q (linha 7) é achado de SQLI001; a com s (linha 8) não pode virar "segura"
    # por causa do sanitizador de XSS: para SQL é valor desconhecido, ou seja, limitação.
    sqli = [a for a in r.achados if a.regra == "SQLI001"]
    assert len(sqli) == 1
    assert any(l.regra == "SQLI001" and l.linha == 8 for l in r.limitacoes)
