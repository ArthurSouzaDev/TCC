from pathlib import Path

from src.scanner import analisar_codigo

EX = Path(__file__).resolve().parent.parent / "exemplos_dev" / "path001"


def rodar(nome):
    return analisar_codigo((EX / nome).read_text(encoding="utf-8"), nome, ["PATH001"])


def test_fileinputstream_concatenado_gera_achado():
    r = rodar("01_file_concatenado.java")
    assert r.estado == "concluido" and len(r.achados) == 1
    a = r.achados[0]
    assert (a.regra, a.cwe, a.linhas) == ("PATH001", 22, [7, 8, 9])
    assert "FileInputStream" in a.destino


def test_caminho_constante_nao_gera_achado():
    r = rodar("02_constante.java")
    assert r.estado == "concluido" and r.achados == []


def test_paths_get_gera_achado():
    r = rodar("03_paths_get.java")
    assert len(r.achados) == 1 and r.achados[0].linhas == [7]


def test_valor_que_passa_por_metodo_vira_desconhecido():
    r = rodar("04_sanitizado_por_metodo.java")
    # new File(nome) é achado (nome é externo, mesmo só para getName: FP declarado);
    # o File da linha 9 recebe valor desconhecido: limitação, não "seguro"
    assert [a.linhas for a in r.achados] == [[7, 8]]
    assert r.estado == "parcial" and any(lim.linha == 9 for lim in r.limitacoes)


def test_destino_dentro_de_if_e_parcial():
    r = rodar("05_destino_dentro_de_if.java")
    assert r.estado == "parcial" and r.achados == []
    assert any("contém destino" in lim.motivo for lim in r.limitacoes)


def test_new_file_com_dois_argumentos():
    c = """class A { void f(Object request) {
        String n = request.getParameter("n");
        java.io.File f = new java.io.File("/base", n);
    } }"""
    assert len(analisar_codigo(c, regras=["PATH001"]).achados) == 1


def test_randomaccessfile_modo_nao_conta():
    c = """class A { void f(Object request) throws Exception {
        String m = request.getParameter("m");
        java.io.RandomAccessFile r = new java.io.RandomAccessFile("/x", m);
    } }"""
    assert analisar_codigo(c, regras=["PATH001"]).achados == []
