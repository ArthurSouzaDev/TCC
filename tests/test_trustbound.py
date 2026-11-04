from pathlib import Path

from src.scanner import analisar_codigo

EX = Path(__file__).resolve().parent.parent / "exemplos_dev" / "trust001"


def rodar(nome):
    return analisar_codigo((EX / nome).read_text(encoding="utf-8"), nome, ["TRUST001"])


def test_valor_externo_na_sessao_gera_achado():
    r = rodar("01_valor_na_sessao.java")
    assert r.estado == "concluido" and len(r.achados) == 1
    a = r.achados[0]
    assert (a.regra, a.cwe, a.linhas) == ("TRUST001", 501, [7, 8])


def test_gravacao_constante_nao_gera_achado():
    r = rodar("02_constante.java")
    assert r.estado == "concluido" and r.achados == []


def test_chave_externa_gera_achado():
    r = rodar("03_chave_externa.java")
    assert len(r.achados) == 1 and r.achados[0].linhas == [6]


def test_request_setattribute_nao_e_sessao():
    r = rodar("04_atributo_do_request.java")
    assert r.estado == "concluido" and r.achados == []


def test_valor_que_passa_por_metodo_e_parcial_nao_seguro():
    r = rodar("05_validado_por_metodo.java")
    assert r.estado == "parcial" and r.achados == []


def test_variavel_reatribuida_deixa_de_ser_sessao():
    c = """class A { void f(Object request, Object outro) {
        Object s = request.getSession();
        s = outro;
        s.setAttribute("a", request.getParameter("a"));
    } }"""
    assert analisar_codigo(c, regras=["TRUST001"]).achados == []


def test_sessao_de_parametro_nao_e_reconhecida():
    # limitação declarada: falso negativo silencioso
    c = """class A { void f(Object request, Object session) {
        session.setAttribute("a", request.getParameter("a"));
    } }"""
    r = analisar_codigo(c, regras=["TRUST001"])
    assert r.achados == [] and r.estado == "concluido"
