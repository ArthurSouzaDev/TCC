"""Destinos em construções que o parser ignorava em silêncio: return, throw, atribuição a campo/array, lambda."""

import pytest

from src.scanner import analisar_codigo

CASOS = [
    ("SQLI001", 'String q = "SELECT * FROM t WHERE id = " + request.getParameter("id");\n        return stmt.executeQuery(q);'),
    ("CMDI001", 'String h = request.getParameter("h");\n        return Runtime.getRuntime().exec("ping " + h);'),
    ("LDAPI001", 'String f = "(uid=" + request.getParameter("u") + ")";\n        return ctx.search("ou=users", f, controls);'),
    ("XPATH001", 'String e = "/u[@n=\'" + request.getParameter("u") + "\']";\n        return xpath.evaluate(e, doc);'),
]


def _metodo(corpo):
    return f"class A {{\n    Object m(HttpServletRequest request) throws Exception {{\n        {corpo}\n    }}\n}}\n"


@pytest.mark.parametrize("regra,corpo", CASOS)
def test_destino_dentro_de_return_gera_achado(regra, corpo):
    r = analisar_codigo(_metodo(corpo), "A.java", [regra])
    assert [a.regra for a in r.achados] == [regra]
    assert r.achados[0].linhas[-1] == 4


def test_return_constante_nao_gera_achado():
    r = analisar_codigo(_metodo('return stmt.executeQuery("SELECT 1");'), "A.java", ["SQLI001"])
    assert r.estado == "concluido" and r.achados == []


def test_destino_em_ternario_no_return_vira_limitacao_nunca_silencio():
    corpo = 'String q = "SELECT " + request.getParameter("c");\n        return ok ? stmt.executeQuery(q) : null;'
    r = analisar_codigo(_metodo(corpo), "A.java", ["SQLI001"])
    assert r.achados == [] and r.estado == "parcial" and r.limitacoes


@pytest.mark.parametrize("corpo", [
    'this.rs = stmt.executeQuery(q);',
    'arr[0] = stmt.executeQuery(q);',
    'throw new RuntimeException(String.valueOf(stmt.executeQuery(q)));',
])
def test_destino_em_campo_array_ou_throw_gera_achado(corpo):
    cod = _metodo('String q = "SELECT " + request.getParameter("c");\n        ' + corpo)
    r = analisar_codigo(cod, "A.java", ["SQLI001"])
    assert [a.regra for a in r.achados] == ["SQLI001"]


@pytest.mark.parametrize("corpo,construcao", [
    ('Runnable r = () -> stmt.executeQuery(q);', "lambda"),
    ('exec.submit(() -> stmt.executeQuery(q));', "lambda"),
    ('Runnable r = new Runnable() { public void run() { stmt.executeQuery(q); } };', "classe anônima"),
])
def test_destino_em_lambda_ou_classe_anonima_vira_limitacao(corpo, construcao):
    cod = _metodo('String q = "SELECT " + request.getParameter("c");\n        ' + corpo)
    r = analisar_codigo(cod, "A.java", ["SQLI001"])
    assert r.achados == [] and r.estado == "parcial"
    assert any(construcao in l.motivo for l in r.limitacoes)
