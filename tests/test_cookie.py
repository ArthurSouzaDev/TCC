from pathlib import Path

from src.scanner import analisar_codigo

EX = Path(__file__).resolve().parent.parent / "exemplos_dev" / "cookie001"


def rodar(nome):
    return analisar_codigo((EX / nome).read_text(encoding="utf-8"), nome, ["COOKIE001"])


def test_sem_secure_gera_achado():
    r = rodar("01_sem_secure.java")
    assert r.estado == "concluido" and len(r.achados) == 1
    a = r.achados[0]
    assert (a.regra, a.cwe, a.linhas) == ("COOKIE001", 614, [6, 8])
    assert "addCookie" in a.destino


def test_com_secure_nao_gera_achado():
    r = rodar("02_com_secure.java")
    assert r.estado == "concluido" and r.achados == []


def test_secure_false_gera_achado():
    r = rodar("03_secure_false.java")
    assert len(r.achados) == 1 and "setSecure(false)" in r.achados[0].motivo


def test_cookie_inline_gera_achado():
    r = rodar("04_inline.java")
    assert len(r.achados) == 1 and r.achados[0].linhas == [6]


def test_secure_dentro_de_if_e_parcial_nao_seguro():
    r = rodar("05_secure_em_if.java")
    assert r.estado == "parcial" and r.achados == []
    assert any("indeterminado" in lim.motivo for lim in r.limitacoes)


def test_cookie_passado_a_auxiliar_e_parcial():
    r = rodar("06_auxiliar.java")
    assert r.estado == "parcial" and r.achados == []


def test_cookie_de_parametro_e_parcial():
    r = rodar("07_cookie_parametro.java")
    assert r.estado == "parcial" and r.achados == []


def test_secure_depois_do_envio_e_parcial():
    r = rodar("08_secure_depois.java")
    assert r.estado == "parcial" and r.achados == []


def test_metodo_sem_addcookie_nao_tem_nada():
    c = 'class A { void f() { Cookie c = new Cookie("a", "b"); } }'
    r = analisar_codigo(c, regras=["COOKIE001"])
    assert r.estado == "concluido" and r.achados == []


def test_dois_cookies_sao_rastreados_separadamente():
    c = """class A { void f(Object response) {
        Cookie a = new Cookie("a", "1");
        Cookie b = new Cookie("b", "2");
        a.setSecure(true);
        response.addCookie(a);
        response.addCookie(b);
    } }"""
    r = analisar_codigo(c, regras=["COOKIE001"])
    assert len(r.achados) == 1 and "'b'" in r.achados[0].motivo


def test_cookie_criado_em_try_e_linear():
    c = """class A { void f(Object response) {
        try { Cookie a = new Cookie("a", "1"); a.setSecure(true); response.addCookie(a); }
        catch (Exception e) { }
    } }"""
    r = analisar_codigo(c, regras=["COOKIE001"])
    assert r.achados == [] and r.estado == "concluido"


def test_reatribuicao_deixa_de_rastrear():
    c = """class A { void f(Object response) {
        Cookie a = new Cookie("a", "1");
        a = outro();
        response.addCookie(a);
    } }"""
    r = analisar_codigo(c, regras=["COOKIE001"])
    assert r.estado == "parcial" and r.achados == []
