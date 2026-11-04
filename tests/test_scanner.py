import json
from pathlib import Path

from src import scanner
from src.scanner import analisar_pasta, main

EX = Path(__file__).resolve().parent.parent / "exemplos_dev"


def test_arquivo_malformado_nao_derruba_o_lote():
    rel = analisar_pasta(EX)
    estados = {Path(a.arquivo).name: a.estado for a in rel.arquivos}
    assert estados["06_malformado.java"] == "erro_parsing"
    assert estados["01_concatenado.java"] == "concluido"
    assert rel.cobertura.total == 6 and rel.cobertura.erro_parsing == 1


def test_ids_unicos_na_execucao():
    rel = analisar_pasta(EX)
    ids = [a.id for r in rel.arquivos for a in r.achados]
    assert ids and len(ids) == len(set(ids))


def test_falha_inesperada_vira_erro_interno(tmp_path, monkeypatch):
    (tmp_path / "A.java").write_text("class A {}", encoding="utf-8")
    monkeypatch.setattr(scanner, "analisar_codigo", lambda *a, **k: 1 / 0)
    rel = scanner.analisar_pasta(tmp_path)
    assert rel.arquivos[0].estado == "erro_interno" and rel.cobertura.erro_interno == 1


def test_cli_exporta_json_e_csv(tmp_path):
    assert main([str(EX), "--saida", str(tmp_path)]) == 0
    dados = json.loads((tmp_path / "relatorio.json").read_text(encoding="utf-8"))
    assert dados["versoes_regras"] == ["SQLI001@0.1.0"]
    assert (tmp_path / "relatorio.csv").read_text(encoding="utf-8").count("\n") == 7
