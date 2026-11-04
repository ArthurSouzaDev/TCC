from pathlib import Path

from src.scanner import analisar_codigo

EX = Path(__file__).resolve().parent.parent / "exemplos_dev" / "cmdi001"


def rodar(nome):
    return analisar_codigo((EX / nome).read_text(encoding="utf-8"), nome, ["CMDI001"])


def test_exec_concatenado_gera_achado():
    r = rodar("01_exec_concatenado.java")
    assert r.estado == "concluido" and len(r.achados) == 1
    a = r.achados[0]
    assert (a.regra, a.cwe, a.linhas) == ("CMDI001", 78, [6, 7, 8])
    assert "getParameter" in a.fonte and "exec" in a.destino


def test_comando_constante_nao_gera_achado():
    r = rodar("02_constante.java")
    assert r.estado == "concluido" and r.achados == []


def test_processbuilder_gera_achado():
    r = rodar("03_processbuilder.java")
    assert len(r.achados) == 1 and "ProcessBuilder" in r.achados[0].destino


def test_array_com_valor_externo_gera_achado():
    r = rodar("04_array.java")
    assert len(r.achados) == 1 and r.achados[0].linhas[-1] == 8


def test_metodo_desconhecido_e_parcial_nao_seguro():
    r = rodar("05_validado_por_metodo.java")
    assert r.estado == "parcial" and r.achados == []


def test_if_e_parcial_nao_seguro():
    r = rodar("06_com_if.java")
    assert r.estado == "parcial" and r.achados == []


def test_valor_externo_so_no_envp_nao_gera_achado():
    c = """class A { void f(Object request) throws Exception {
        String e = request.getParameter("e");
        Runtime.getRuntime().exec("ls", e);
    } }"""
    assert analisar_codigo(c, regras=["CMDI001"]).achados == []


def test_command_do_processbuilder():
    c = """class A { void f(Object request, ProcessBuilder pb) {
        String x = request.getParameter("x");
        pb.command("sh", x);
    } }"""
    assert len(analisar_codigo(c, regras=["CMDI001"]).achados) == 1


def test_if_com_destino_dentro_e_limitacao():
    c = """class A { void f(Object request, boolean b) throws Exception {
        String x = request.getParameter("x");
        if (b) { Runtime.getRuntime().exec(x); }
    } }"""
    r = analisar_codigo(c, regras=["CMDI001"])
    assert r.estado == "parcial" and r.achados == []
    assert any("contém destino" in lim.motivo for lim in r.limitacoes)


def test_if_sem_relacao_com_destino_nao_torna_parcial():
    c = """class A { void f(Object request, boolean b) throws Exception {
        String x = request.getParameter("x");
        int n = 0;
        if (b) { n = 1; }
        Runtime.getRuntime().exec("ls " + x);
    } }"""
    r = analisar_codigo(c, regras=["CMDI001"])
    assert r.estado == "concluido" and len(r.achados) == 1


def test_nao_interfere_com_sqli():
    c = """class A { void f(Object request, Object stmt) throws Exception {
        String x = request.getParameter("x");
        stmt.executeQuery("SELECT " + x);
    } }"""
    assert analisar_codigo(c, regras=["CMDI001"]).achados == []
    assert len(analisar_codigo(c, regras=["SQLI001"]).achados) == 1
