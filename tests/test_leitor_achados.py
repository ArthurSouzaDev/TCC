"""Leitor do achados.csv (pedido do autor, 18/11/2026): leitura, filtros, edição da triagem e a página."""

import json
from pathlib import Path

import pytest
from streamlit.testing.v1 import AppTest

from src.interpretador_ia import interpretar
from src.leitor_achados import CsvInvalido, aplicar_edicoes, filtrar, ler, para_bytes
from src.relatorio import COLUNAS_ACHADOS, exportar_csv_achados, salvar_execucao
from src.scanner import analisar_pasta

RAIZ = Path(__file__).resolve().parent.parent
EX = RAIZ / "exemplos_dev"
RESPOSTA = json.dumps({"explicacoes": [{
    "id_achado": "F-0001", "explicacao": "Concatena o id na consulta.", "correcao_sugerida": "PreparedStatement",
    "codigo_corrigido": "        PreparedStatement ps = conn.prepareStatement(\"SELECT 1 WHERE id = ?\");",
    "linha_inicio": 8, "linha_fim": 9}]})


@pytest.fixture
def csv_achados(tmp_path):
    rel = analisar_pasta(EX)
    exportar_csv_achados(rel, tmp_path / "a.csv")
    return (tmp_path / "a.csv").read_bytes(), rel


def test_le_o_csv_do_proprio_scanner(csv_achados):
    dados, rel = csv_achados
    linhas = ler(dados)
    assert [l["ID"] for l in linhas] == [x.id for a in rel.arquivos for x in a.achados]
    assert list(linhas[0]) == COLUNAS_ACHADOS and linhas[0]["Situação"] == "a verificar"


def test_volta_identico_sem_edicao(csv_achados):
    dados, _ = csv_achados
    assert para_bytes(ler(dados)) == dados


def test_aceita_csv_salvo_pelo_excel_em_cp1252_e_virgula():
    texto = "ID,Vulnerabilidade,Arquivo,Linha,Situação\nF-0001,SQL Injection,a.java,8,confirmado\n"
    [l] = ler(texto.encode("cp1252"))
    assert l["Situação"] == "confirmado" and l["Responsável"] == "" and l["Observações"] == ""


def test_rejeita_csv_de_outro_formato():
    with pytest.raises(CsvInvalido, match="faltam"):
        ler("caso;regra\nX;Y\n".encode("utf-8"))
    with pytest.raises(CsvInvalido, match="repetidos"):
        ler("ID;Vulnerabilidade;Arquivo;Linha\nF-0001;a;b;1\nF-0001;a;b;1\n".encode("utf-8"))


def test_edicao_so_muda_colunas_de_triagem(csv_achados):
    linhas = ler(csv_achados[0])
    novas = aplicar_edicoes(linhas, {"F-0001": {"Situação": "falso positivo", "Responsável": "A",
                                                "Vulnerabilidade": "inventada"}, "F-9999": {"Situação": "x"}})
    assert novas[0]["Situação"] == "falso positivo" and novas[0]["Responsável"] == "A"
    assert novas[0]["Vulnerabilidade"] == linhas[0]["Vulnerabilidade"]  # coluna do scanner não muda
    assert novas[1:] == linhas[1:] and linhas[0]["Situação"] == "a verificar"  # original intacto


def test_filtros(csv_achados):
    linhas = ler(csv_achados[0])
    sqli = filtrar(linhas, vulnerabilidades=[linhas[0]["Vulnerabilidade"]])
    assert sqli and all(l["Vulnerabilidade"] == linhas[0]["Vulnerabilidade"] for l in sqli)
    assert filtrar(linhas) == linhas
    assert filtrar(linhas, busca=linhas[0]["Arquivo"].upper())[0] == linhas[0]
    assert filtrar(linhas, situacoes=["corrigido"]) == []


def test_pagina_abre_execucao_salva_e_grava_triagem(monkeypatch, tmp_path):
    monkeypatch.setenv("EXECUCOES_DIR", str(tmp_path))
    sqli = EX / "01_concatenado.java"
    rel = analisar_pasta(sqli)
    pasta = salvar_execucao(rel, interpretar(rel, lambda p: RESPOSTA, "falso"),
                            {rel.arquivos[0].arquivo: sqli.read_text(encoding="utf-8")}, tmp_path)
    at = AppTest.from_file("../pages/3_Leitor_de_achados.py", default_timeout=30).run()
    assert not at.exception  # a análise mais recente abre sozinha
    assert any("Concatena o id na consulta." in i.value for i in at.info)
    codigos = [c.value for c in at.code]
    assert any("PreparedStatement ps" in c for c in codigos)  # correção ao lado do código atual
    assert any("executeQuery" in c or "SELECT" in c for c in codigos)
    radio = next(r for r in at.radio if r.label == "Situação")
    radio.set_value("confirmado")
    next(t for t in at.text_input if t.label == "Responsável").input("Ana")
    next(b for b in at.button if b.label == "Salvar").click().run()
    assert not at.exception
    [linha] = ler((pasta / "achados.csv").read_bytes())
    assert linha["Situação"] == "confirmado" and linha["Responsável"] == "Ana"
    assert linha["Explicação da IA"] == "Concatena o id na consulta."  # o resto não muda
    assert any("1 de 1" in m.value for m in at.metric)
    at.tabs[2]  # aba de gráficos existe e renderizou sem erro


def test_pagina_sem_execucoes_orienta(monkeypatch, tmp_path):
    monkeypatch.setenv("EXECUCOES_DIR", str(tmp_path))
    at = AppTest.from_file("../pages/3_Leitor_de_achados.py", default_timeout=30).run()
    assert not at.exception and at.info  # mostra o upload, sem quebrar


def test_pagina_varios_achados_navega_e_filtra(monkeypatch, tmp_path):
    monkeypatch.setenv("EXECUCOES_DIR", str(tmp_path))
    rel = analisar_pasta(EX)
    salvar_execucao(rel, None, None, tmp_path)
    at = AppTest.from_file("../pages/3_Leitor_de_achados.py", default_timeout=30).run()
    assert not at.exception
    next(b for b in at.button if b.label == "Próximo ▶").click().run()
    assert not at.exception
    next(t for t in at.toggle if t.label.startswith("Mostrar só")).set_value(True).run()
    assert not at.exception
    next(b for b in at.button if b.label.startswith("Salvar e ir")).click().run()
    assert not at.exception
