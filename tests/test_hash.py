from pathlib import Path

from src.scanner import analisar_codigo

EX = Path(__file__).resolve().parent.parent / "exemplos_dev" / "hash001"


def rodar(nome):
    return analisar_codigo((EX / nome).read_text(encoding="utf-8"), nome, ["HASH001"])


def test_md5_gera_achado():
    r = rodar("01_md5.java")
    assert r.estado == "concluido" and len(r.achados) == 1
    a = r.achados[0]
    assert (a.regra, a.cwe, a.linhas) == ("HASH001", 328, [6])
    assert "MD5" in a.motivo


def test_sha256_nao_gera_achado():
    r = rodar("02_sha256.java")
    assert r.estado == "concluido" and r.achados == []


def test_variavel_com_literal_e_resolvida():
    r = rodar("03_variavel_literal.java")
    assert len(r.achados) == 1 and r.achados[0].linhas == [7]


def test_algoritmo_desconhecido_e_parcial():
    r = rodar("04_parametro.java")
    assert r.estado == "parcial" and r.achados == []
    assert any("algoritmo" in lim.motivo for lim in r.limitacoes)


def test_uso_dentro_de_if_e_visto_sem_fluxo():
    r = rodar("05_dentro_de_if.java")
    assert r.estado == "concluido" and len(r.achados) == 1 and r.achados[0].linhas == [7]


def test_algoritmo_escrito_em_if_e_parcial_nao_seguro():
    r = rodar("07_variavel_escrita_em_if.java")
    assert r.estado == "parcial" and r.achados == []


def test_uso_dentro_de_catch_e_visto():
    c = """class A { void f() { try { x(); } catch (Exception e) {
        java.security.MessageDigest m = java.security.MessageDigest.getInstance("MD5"); } } }"""
    assert len(analisar_codigo(c, regras=["HASH001"]).achados) == 1


def test_if_irrelevante_nao_torna_parcial():
    r = rodar("06_sem_digest.java")
    assert r.estado == "concluido" and r.achados == []


def test_variantes_de_algoritmo():
    def n(alg):
        c = f'class A {{ void f() throws Exception {{ java.security.MessageDigest.getInstance("{alg}"); }} }}'
        return len(analisar_codigo(c, regras=["HASH001"]).achados)
    assert [n(a) for a in ("md5", "SHA", "SHA1", "MD2", "SHA-512", "SHA3-256")] == [1, 1, 1, 1, 0, 0]


def test_outra_classe_com_getinstance_nao_e_sinalizada():
    c = 'class A { void f() throws Exception { javax.crypto.Cipher.getInstance("MD5"); } }'
    assert analisar_codigo(c, regras=["HASH001"]).achados == []


def test_digestutils():
    c = 'class A { void f(String s) { String h = DigestUtils.md5Hex(s); } }'
    assert len(analisar_codigo(c, regras=["HASH001"]).achados) == 1
