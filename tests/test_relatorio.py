import csv
from pathlib import Path

from src.regras import REGRAS
from src.regras.guia import GUIA
from src.relatorio import SEP, exportar_csv, exportar_csv_achados, linhas_arquivos, linhas_limitacoes
from src.scanner import analisar_pasta


def _ler(caminho):
    with caminho.open(encoding="utf-8-sig") as f:
        return list(csv.DictReader(f, delimiter=SEP))


def test_planilha_de_triagem_tem_codigo_correcao_e_colunas_de_acompanhamento(tmp_path):
    rel = analisar_pasta(Path("exemplos_dev/01_concatenado.java"))
    exportar_csv_achados(rel, tmp_path / "a.csv")
    (ach,) = _ler(tmp_path / "a.csv")
    assert ach["ID"] == "F-0001" and ach["Vulnerabilidade"] == "SQL Injection" and ach["CWE"] == "CWE-89"
    assert ach["Linha"] == "9" and "executeQuery" in ach["Código na linha"]
    assert ach["Caminho do dado"].startswith("id recebe request.getParameter") and ach["Caminho do dado"].endswith("(linha 9)")
    assert "PreparedStatement" in ach["Como corrigir"] and ach["Categoria OWASP Top 10"].startswith("A03")
    assert ach["Situação"] == "a verificar" and ach["Responsável"] == "" and ach["Explicação da IA"] == ""
    assert (tmp_path / "a.csv").read_bytes().startswith(b"\xef\xbb\xbf")  # BOM: Excel abre com acentos


def test_codigo_da_linha_vem_do_texto_quando_arquivo_nao_existe(tmp_path):
    arq = tmp_path / "Md5.java"
    arq.write_text(Path("exemplos_dev/hash001/01_md5.java").read_text(encoding="utf-8"), encoding="utf-8")
    rel = analisar_pasta(arq)
    texto = arq.read_text(encoding="utf-8")
    arq.unlink()
    exportar_csv_achados(rel, tmp_path / "a.csv", codigos={rel.arquivos[0].arquivo: texto})
    (ach,) = _ler(tmp_path / "a.csv")
    assert 'getInstance("MD5")' in ach["Código na linha"]
    assert ach["Caminho do dado"] == "não se aplica (regra de padrão)"


def test_arquivos_e_limitacoes_em_linguagem_simples():
    rel = analisar_pasta(Path("exemplos_dev/05_metodo_auxiliar.java"))
    (arq,) = linhas_arquivos(rel)
    assert arq["Resultado"].startswith("Análise incompleta") and arq["O que não foi analisado"]
    assert linhas_limitacoes(rel)[0]["Regra"] == "SQLI001"


def test_toda_regra_tem_guia():
    for rid in REGRAS:
        assert {"tipo", "owasp", "significado", "como_corrigir", "referencia"} <= GUIA[rid].keys(), rid


def test_relatorio_csv_completo_tem_tudo_do_json(tmp_path):
    from src.schemas import Explicacao, Interpretacao
    rel = analisar_pasta(Path("exemplos_dev/01_concatenado.java"))
    interp = Interpretacao(status="ok", modelo="gemini-3.5-flash",
                           explicacoes=[Explicacao(id_achado="F-0001", explicacao="Explicação X", correcao_sugerida="Y")])
    exportar_csv(rel, tmp_path / "r.csv", interp=interp)
    with (tmp_path / "r.csv").open(encoding="utf-8-sig") as f:
        linhas = list(csv.reader(f, delimiter=SEP))
    texto = "\n".join(SEP.join(l) for l in linhas)
    a = rel.arquivos[0]
    x = a.achados[0]
    for valor in (rel.execucao_id, rel.iniciado_em, rel.versao_scanner, rel.versoes_regras[0], rel.entrada,
                  a.hash_arquivo.removeprefix("sha256:"), a.estado, x.fonte, x.destino, x.evidencia, x.motivo,
                  x.metodo, *rel.limitacoes_gerais, "Explicação X", "gemini-3.5-flash"):
        assert valor in texto, valor
    cab = next(l for l in linhas if l and l[0] == "ID")
    assert {"Fonte", "Destino", "Evidência", "Todas as linhas", "Como corrigir", "Situação"} <= set(cab)
