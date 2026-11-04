from pathlib import Path

from src.scanner import analisar_codigo

EX = Path(__file__).resolve().parent.parent / "exemplos_dev" / "xpath001"


def rodar(nome):
    return analisar_codigo((EX / nome).read_text(encoding="utf-8"), nome, ["XPATH001"])


def test_evaluate_concatenado_gera_achado():
    r = rodar("01_evaluate_concatenado.java")
    assert r.estado == "concluido" and len(r.achados) == 1
    a = r.achados[0]
    assert (a.regra, a.cwe, a.linhas) == ("XPATH001", 643, [7, 8, 9])


def test_expressao_constante_nao_gera_achado():
    r = rodar("02_constante.java")
    assert r.estado == "concluido" and r.achados == []


def test_compile_gera_achado():
    r = rodar("03_compile.java")
    assert len(r.achados) == 1 and r.achados[0].linhas == [7]


def test_valor_so_no_documento_nao_gera_achado():
    r = rodar("04_valor_so_no_documento.java")
    assert r.estado == "concluido" and r.achados == []


def test_destino_dentro_de_if_e_parcial():
    r = rodar("05_dentro_de_if.java")
    assert r.estado == "parcial" and r.achados == []
    assert any("contém destino" in lim.motivo for lim in r.limitacoes)


def test_compile_de_regex_e_falso_positivo_conhecido():
    c = """class A { void f(Object request) {
        String x = request.getParameter("x");
        Pattern.compile(x);
    } }"""
    assert len(analisar_codigo(c, regras=["XPATH001"]).achados) == 1  # limitação declarada
