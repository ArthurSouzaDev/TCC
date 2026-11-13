import io
import zipfile
from pathlib import Path

import pytest

from src.entrada import EntradaInvalida, adicionar, analisar_textos, ler_zip, nome_seguro

SQLI = Path("exemplos_dev/01_concatenado.java").read_text(encoding="utf-8")
MD5 = Path("exemplos_dev/hash001/01_md5.java").read_text(encoding="utf-8")


def _zip(arquivos):
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        for nome, texto in arquivos.items():
            z.writestr(nome, texto)
    return buf.getvalue()


def test_varios_arquivos_numa_execucao_com_nomes_originais():
    rel = analisar_textos({"a/Sqli.java": SQLI, "Md5.java": MD5})
    assert sorted(a.arquivo for a in rel.arquivos) == ["Md5.java", "a/Sqli.java"]
    assert rel.cobertura.total == 2 and rel.entrada == "2 arquivos enviados pela interface"
    regras = {x.regra for a in rel.arquivos for x in a.achados}
    assert {"SQLI001", "HASH001"} <= regras
    ids = [x.id for a in rel.arquivos for x in a.achados]
    assert len(ids) == len(set(ids))  # IDs únicos na execução inteira
    assert "Temp" not in rel.model_dump_json() and "tmp" not in rel.arquivos[0].arquivo


def test_um_arquivo_usa_o_proprio_nome():
    rel = analisar_textos({"Sqli.java": SQLI})
    assert rel.entrada == "Sqli.java" and rel.arquivos[0].arquivo == "Sqli.java"


def test_zip_le_so_java_e_mantem_pastas():
    dados = _zip({"proj/src/A.java": SQLI, "proj/README.md": "x", "proj/src/b/B.java": MD5})
    assert sorted(ler_zip(dados)) == ["proj/src/A.java", "proj/src/b/B.java"]


def test_zip_com_caminho_malicioso_fica_dentro_da_pasta():
    nomes = ler_zip(_zip({"../../fora/X.java": SQLI, "/abs/Y.java": MD5}))
    assert sorted(nomes) == ["abs/Y.java", "fora/X.java"]
    assert nome_seguro("C:/Windows/Z.java") == "Windows/Z.java" and nome_seguro("..") is None


def test_zip_invalido_e_entrada_vazia():
    with pytest.raises(EntradaInvalida):
        ler_zip(b"nao e zip")
    with pytest.raises(EntradaInvalida):
        analisar_textos({})


def test_nomes_repetidos_nao_se_sobrescrevem():
    d = {}
    for _ in range(3):
        adicionar(d, "A.java", SQLI)
    assert list(d) == ["A.java", "A (2).java", "A (3).java"]
