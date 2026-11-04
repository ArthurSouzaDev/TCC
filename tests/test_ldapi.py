from pathlib import Path

from src.scanner import analisar_codigo

EX = Path(__file__).resolve().parent.parent / "exemplos_dev" / "ldapi001"


def rodar(nome):
    return analisar_codigo((EX / nome).read_text(encoding="utf-8"), nome, ["LDAPI001"])


def test_filtro_concatenado_gera_achado():
    r = rodar("01_filtro_concatenado.java")
    assert r.estado == "concluido" and len(r.achados) == 1
    a = r.achados[0]
    assert (a.regra, a.cwe, a.linhas) == ("LDAPI001", 90, [7, 8, 9])


def test_filtro_constante_nao_gera_achado():
    r = rodar("02_constante.java")
    assert r.estado == "concluido" and r.achados == []


def test_filtro_parametrizado_nao_gera_achado():
    r = rodar("03_filtro_parametrizado.java")
    assert r.estado == "concluido" and r.achados == []


def test_nome_base_externo_gera_achado():
    r = rodar("04_dn_externo.java")
    assert len(r.achados) == 1 and r.achados[0].linhas == [7]


def test_metodo_desconhecido_e_parcial_nao_seguro():
    r = rodar("05_escapado_por_metodo.java")
    assert r.estado == "parcial" and r.achados == []


def test_search_com_um_argumento_nao_e_destino():
    c = """class A { void f(Object request, Object s) {
        String x = request.getParameter("x");
        s.search(x);
    } }"""
    assert analisar_codigo(c, regras=["LDAPI001"]).achados == []
