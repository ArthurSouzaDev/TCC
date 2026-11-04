from pathlib import Path

from src.scanner import analisar_codigo

EX = Path(__file__).resolve().parent.parent / "exemplos_dev" / "weakrand001"


def rodar(nome):
    return analisar_codigo((EX / nome).read_text(encoding="utf-8"), nome, ["WEAKRAND001"])


def test_new_random_gera_achado():
    r = rodar("01_random_token.java")
    assert r.estado == "concluido" and len(r.achados) == 1
    a = r.achados[0]
    assert (a.regra, a.cwe, a.linhas) == ("WEAKRAND001", 330, [6])


def test_math_random_gera_achado():
    r = rodar("02_math_random.java")
    assert len(r.achados) == 1 and r.achados[0].linhas == [4]


def test_secure_random_nao_gera_achado():
    r = rodar("03_secure_random.java")
    assert r.estado == "concluido" and r.achados == []


def test_gerador_de_origem_desconhecida_e_parcial():
    r = rodar("04_gerador_parametro.java")
    assert r.estado == "parcial" and r.achados == []
    assert any("gerador" in lim.motivo for lim in r.limitacoes)


def test_new_random_dentro_de_catch_e_visto():
    r = rodar("05_dentro_de_try.java")
    assert len(r.achados) == 1 and r.achados[0].linhas == [9]


def test_encadeado_conta_uma_vez():
    c = "class A { long f() { return 0; } void g() { long x = new java.util.Random().nextLong(); } }"
    r = analisar_codigo(c, regras=["WEAKRAND001"])
    assert len(r.achados) == 1 and r.estado == "concluido"


def test_thread_local_random():
    c = "class A { void g() { int x = ThreadLocalRandom.current().nextInt(); } }"
    assert len(analisar_codigo(c, regras=["WEAKRAND001"]).achados) == 1


def test_secure_random_get_instance_nao_e_sinalizado():
    c = """class A { void g() throws Exception {
        java.security.SecureRandom r = java.security.SecureRandom.getInstance("SHA1PRNG");
        int x = r.nextInt(); } }"""
    r = analisar_codigo(c, regras=["WEAKRAND001"])
    assert r.achados == [] and r.estado == "concluido"


def test_variavel_escrita_em_if_perde_a_origem():
    c = """class A { void g(boolean b) {
        java.util.Random r = null;
        if (b) { r = other(); }
        int x = r.nextInt(); } }"""
    r = analisar_codigo(c, regras=["WEAKRAND001"])
    assert r.estado == "parcial"
