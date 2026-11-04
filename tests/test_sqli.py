from pathlib import Path

import pytest

from src.regras import REGRAS, selecionar
from src.scanner import analisar_codigo

EX = Path(__file__).resolve().parent.parent / "exemplos_dev"


def rodar(nome, regras=("SQLI001",)):
    return analisar_codigo((EX / nome).read_text(encoding="utf-8"), nome, list(regras))


def test_concatenado_gera_achado():
    r = rodar("01_concatenado.java")
    assert r.estado == "concluido"
    assert len(r.achados) == 1
    a = r.achados[0]
    assert (a.id, a.regra, a.cwe) == ("F-0001", "SQLI001", 89)
    assert a.linhas == [7, 8, 9]
    assert "getParameter" in a.fonte and "executeQuery" in a.destino


def test_parametrizado_nao_gera_achado():
    r = rodar("02_parametrizado.java")
    assert r.estado == "concluido" and r.achados == []


def test_constante_nao_gera_achado():
    r = rodar("03_constante.java")
    assert r.estado == "concluido" and r.achados == []


def test_redefinido_limpa_a_marca():
    r = rodar("04_redefinido.java")
    assert r.estado == "concluido" and r.achados == []


def test_metodo_auxiliar_e_parcial_nao_seguro():
    r = rodar("05_metodo_auxiliar.java")
    assert r.estado == "parcial"
    assert r.achados == []
    assert any("origem da consulta" in lim.motivo for lim in r.limitacoes)


def test_malformado_vira_erro_parsing():
    r = rodar("06_malformado.java")
    assert r.estado == "erro_parsing" and r.erro


def test_prepare_statement_com_consulta_contaminada():
    codigo = """class A { void f(javax.servlet.http.HttpServletRequest request, java.sql.Connection conn) {
        String id = request.getParameter("id");
        String sql = "SELECT * FROM t WHERE id = " + id;
        java.sql.PreparedStatement ps = conn.prepareStatement(sql);
    } }"""
    r = analisar_codigo(codigo, regras=["SQLI001"])
    assert len(r.achados) == 1 and "prepareStatement" in r.achados[0].destino


def test_copia_e_concatenacao_incremental():
    codigo = """class A { void f(Object request, Object stmt) {
        String a = request.getParameter("x");
        String b = a;
        String sql = "SELECT ";
        sql += b;
        stmt.executeUpdate(sql);
    } }"""
    r = analisar_codigo(codigo, regras=["SQLI001"])
    assert len(r.achados) == 1
    assert r.achados[0].linhas == [2, 3, 5, 6]


def test_if_torna_parcial_e_invalida_variavel():
    codigo = """class A { void f(Object request, Object stmt) {
        String s = "ok";
        if (cond) { s = request.getParameter("x"); }
        stmt.executeQuery(s);
    } }"""
    r = analisar_codigo(codigo, regras=["SQLI001"])
    assert r.estado == "parcial"
    assert r.achados == []  # não conclui nada: variável virou desconhecida
    assert any("if" in lim.motivo for lim in r.limitacoes)


def test_try_catch_e_analisado_linearmente():
    codigo = """class A { void f(Object request, Object stmt) {
        String s = request.getParameter("x");
        try { stmt.executeQuery("SELECT " + s); } catch (Exception e) { }
    } }"""
    r = analisar_codigo(codigo, regras=["SQLI001"])
    assert len(r.achados) == 1 and r.estado == "concluido"


def test_fonte_direta_no_destino():
    codigo = 'class A { void f(Object request, Object stmt) { stmt.execute(request.getParameter("q")); } }'
    assert len(analisar_codigo(codigo, regras=["SQLI001"]).achados) == 1


def test_relatorio_registra_regras_executadas():
    r = rodar("03_constante.java")
    assert r.regras_executadas == ["SQLI001@0.1.0"]


def test_selecao_dedicada_e_geral():
    assert [r.id for r in selecionar(["SQLI001"])] == ["SQLI001"]
    assert [r.id for r in selecionar(None)] == list(REGRAS)
    with pytest.raises(KeyError):
        selecionar(["REGRA_INEXISTENTE"])
