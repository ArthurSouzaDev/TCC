from pathlib import Path

from src.regras.crypto import avaliar_transformacao
from src.scanner import analisar_codigo

EX = Path(__file__).resolve().parent.parent / "exemplos_dev" / "crypto001"


def rodar(nome):
    return analisar_codigo((EX / nome).read_text(encoding="utf-8"), nome, ["CRYPTO001"])


def test_des_gera_achado():
    r = rodar("01_des.java")
    assert r.estado == "concluido" and len(r.achados) == 1
    a = r.achados[0]
    assert (a.regra, a.cwe, a.linhas) == ("CRYPTO001", 327, [6])


def test_aes_ecb_gera_achado():
    r = rodar("02_aes_ecb.java")
    assert len(r.achados) == 1 and "ECB" in r.achados[0].motivo


def test_aes_gcm_nao_gera_achado():
    r = rodar("03_aes_gcm.java")
    assert r.estado == "concluido" and r.achados == []


def test_aes_sem_modo_e_resolvido_via_variavel():
    r = rodar("04_aes_sem_modo.java")
    assert len(r.achados) == 1 and r.achados[0].linhas == [7]


def test_transformacao_desconhecida_e_parcial():
    r = rodar("05_transformacao_parametro.java")
    assert r.estado == "parcial" and r.achados == []
    assert any("transformação" in lim.motivo for lim in r.limitacoes)


def test_tabela_de_transformacoes():
    fracas = ["DES", "desede/CBC/PKCS5Padding", "RC4", "ARCFOUR", "RC2/CBC/PKCS5Padding",
              "AES/ECB/NoPadding", "AES", "TripleDES"]
    fortes = ["AES/CBC/PKCS5Padding", "AES/GCM/NoPadding", "ChaCha20-Poly1305",
              "RSA/ECB/OAEPWithSHA-256AndMGF1Padding", "RSA/ECB/PKCS1Padding", "Blowfish"]
    assert all(avaliar_transformacao(t) for t in fracas)
    assert not any(avaliar_transformacao(t) for t in fortes)


def test_outro_getinstance_nao_e_cifra():
    c = 'class A { void f() throws Exception { java.security.MessageDigest.getInstance("DES"); } }'
    assert analisar_codigo(c, regras=["CRYPTO001"]).achados == []
