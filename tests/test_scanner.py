import json
import shutil
from pathlib import Path

import pytest

from src import scanner
from src.scanner import analisar_pasta, main

EX_ORIG = Path(__file__).resolve().parent.parent / "exemplos_dev"


@pytest.fixture
def EX(tmp_path):
    """Só os 6 exemplos básicos (01 a 06), para os testes não dependerem de exemplos de outras regras."""
    for f in EX_ORIG.glob("0[1-6]_*.java"):
        shutil.copy(f, tmp_path / f.name)
    return tmp_path


def test_arquivo_malformado_nao_derruba_o_lote(EX):
    rel = analisar_pasta(EX, ["SQLI001"])
    estados = {Path(a.arquivo).name: a.estado for a in rel.arquivos}
    assert estados["06_malformado.java"] == "erro_parsing"
    assert estados["01_concatenado.java"] == "concluido"
    assert rel.cobertura.total == 6 and rel.cobertura.erro_parsing == 1


def test_ids_unicos_na_execucao(EX):
    rel = analisar_pasta(EX, ["SQLI001"])
    ids = [a.id for r in rel.arquivos for a in r.achados]
    assert ids and len(ids) == len(set(ids))


def test_falha_inesperada_vira_erro_interno(tmp_path, monkeypatch):
    (tmp_path / "A.java").write_text("class A {}", encoding="utf-8")
    monkeypatch.setattr(scanner, "analisar_codigo", lambda *a, **k: 1 / 0)
    rel = scanner.analisar_pasta(tmp_path)
    assert rel.arquivos[0].estado == "erro_interno" and rel.cobertura.erro_interno == 1


def test_cli_exporta_json_e_csv(EX, tmp_path):
    saida = tmp_path / "saida"
    assert main([str(EX), "--regras", "SQLI001", "--saida", str(saida)]) == 0
    tmp_path = saida
    dados = json.loads((tmp_path / "relatorio.json").read_text(encoding="utf-8"))
    assert dados["versoes_regras"] == ["SQLI001@0.1.0"]
    texto = (tmp_path / "relatorio.csv").read_text(encoding="utf-8-sig")
    for secao in ("RESUMO DA EXECUÇÃO", "ARQUIVOS", "ACHADOS", "LIMITAÇÕES"):
        assert secao in texto
    assert (tmp_path / "achados.csv").exists()
