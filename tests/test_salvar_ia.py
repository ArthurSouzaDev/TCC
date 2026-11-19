"""Explicação da IA salva no JSON e no CSV e cache local, para não gastar requisição após F5 (issue #55)."""

import json
from pathlib import Path

import pytest

from src.cache_ia import com_cache
from src.entrada import EntradaInvalida, abrir_relatorio_salvo
from src.interpretador_ia import interpretar
from src.interpretador_ia import montar_prompt
from src.relatorio import (com_ia, exportar_csv, exportar_csv_achados, exportar_json, listar_execucoes,
                           salvar_execucao)
from src.scanner import analisar_pasta
from src.schemas import RelatorioExecucao

SQLI = Path(__file__).resolve().parent.parent / "exemplos_dev" / "01_concatenado.java"
RESPOSTA = json.dumps({"explicacoes": [{
    "id_achado": "F-0001", "explicacao": "Concatena o id na consulta.", "correcao_sugerida": "PreparedStatement",
    "codigo_corrigido": "        PreparedStatement ps = conn.prepareStatement(\"SELECT 1 WHERE id = ?\");",
    "linha_inicio": 8, "linha_fim": 9}]})


@pytest.fixture
def rel_e_interp():
    rel = analisar_pasta(SQLI)
    return rel, interpretar(rel, lambda p: RESPOSTA, "falso")


def test_json_exportado_leva_a_ia_e_volta_igual(tmp_path, rel_e_interp):
    rel, interp = rel_e_interp
    exportar_json(rel, tmp_path / "r.json", interp)
    bruto = json.loads((tmp_path / "r.json").read_text(encoding="utf-8"))
    assert bruto["interpretacao_ia"]["explicacoes"][0]["codigo_corrigido"].strip().startswith("PreparedStatement")
    assert bruto["arquivos"] == json.loads(rel.model_dump_json())["arquivos"]  # achados intactos
    rel2, interp2, cod2 = abrir_relatorio_salvo((tmp_path / "r.json").read_bytes())
    assert interp2 == interp and rel2.interpretacao_ia is None and rel2.arquivos == rel.arquivos
    assert cod2 == {}  # sem `codigos`, o código-fonte não vai para o JSON


def test_json_sem_ia_continua_como_antes(tmp_path, rel_e_interp):
    rel, _ = rel_e_interp
    exportar_json(rel, tmp_path / "r.json")
    assert json.loads((tmp_path / "r.json").read_text(encoding="utf-8"))["interpretacao_ia"] is None
    assert com_ia(rel, None) is rel


def test_relatorio_antigo_sem_o_campo_abre():
    antigo = next(Path(__file__).resolve().parent.parent.glob("resultados/2026-11-03_piloto/relatorio.json"))
    rel, interp, cod = abrir_relatorio_salvo(antigo.read_bytes())
    assert interp is None and rel.arquivos and cod == {}


def test_arquivo_que_nao_e_relatorio():
    with pytest.raises(EntradaInvalida):
        abrir_relatorio_salvo(b'{"qualquer": 1}')
    with pytest.raises(EntradaInvalida):
        abrir_relatorio_salvo(b"nao e json")


def test_csv_reaberto_continua_com_a_ia(tmp_path, rel_e_interp):
    """Depois de reabrir o JSON, os CSVs saem com a explicação e o código corrigido, sem nova requisição."""
    rel, interp = rel_e_interp
    exportar_json(rel, tmp_path / "r.json", interp)
    rel2, interp2, _ = abrir_relatorio_salvo((tmp_path / "r.json").read_bytes())
    exportar_csv_achados(rel2, tmp_path / "a.csv", interp=interp2)
    exportar_csv(rel2, tmp_path / "c.csv", interp=interp2)
    a = (tmp_path / "a.csv").read_text(encoding="utf-8-sig")
    assert "Concatena o id na consulta." in a and "[substitui as linhas 8 a 9]" in a
    assert "Concatena o id na consulta." in (tmp_path / "c.csv").read_text(encoding="utf-8-sig")


def test_cache_evita_segunda_requisicao(tmp_path):
    chamadas = []

    def cliente(p):
        chamadas.append(p)
        return RESPOSTA

    rel = analisar_pasta(SQLI)
    c1 = com_cache(cliente, "m", tmp_path)
    r1 = interpretar(rel, c1, "m")
    assert not c1.do_cache and len(chamadas) == 1
    rel_de_novo = analisar_pasta(SQLI)  # F5: nova execução do scanner, mesmo código
    c2 = com_cache(cliente, "m", tmp_path)
    r2 = interpretar(rel_de_novo, c2, "m")
    assert c2.do_cache and len(chamadas) == 1, "a segunda vez não pode chamar a API"
    assert r2.explicacoes == r1.explicacoes


def test_cache_separa_modelo_e_codigo(tmp_path):
    chamadas = []
    cliente = lambda p: chamadas.append(p) or RESPOSTA  # noqa: E731
    rel = analisar_pasta(SQLI)
    interpretar(rel, com_cache(cliente, "m1", tmp_path), "m1")
    interpretar(rel, com_cache(cliente, "m2", tmp_path), "m2")  # outro modelo: outra requisição
    assert len(chamadas) == 2


def test_resposta_invalida_nao_vai_para_o_cache(tmp_path):
    chamadas = []
    cliente = lambda p: chamadas.append(p) or "não é json"  # noqa: E731
    rel = analisar_pasta(SQLI)
    interpretar(rel, com_cache(cliente, "m", tmp_path), "m", tentativas=1)
    interpretar(rel, com_cache(cliente, "m", tmp_path), "m", tentativas=1)
    assert len(chamadas) == 2 and not list(tmp_path.iterdir())


def test_campo_novo_e_opcional_no_modelo():
    assert not RelatorioExecucao.model_fields["interpretacao_ia"].is_required()


# --- gravação automática com o código-fonte (pedido do autor, 18/11/2026) ---

def test_json_com_codigo_fonte_volta_igual(tmp_path, rel_e_interp):
    rel, interp = rel_e_interp
    codigo = SQLI.read_text(encoding="utf-8")
    codigos = {rel.arquivos[0].arquivo: codigo, "outro.java": "nao entra: nao esta no relatorio"}
    exportar_json(rel, tmp_path / "r.json", interp, codigos)
    rel2, interp2, cod2 = abrir_relatorio_salvo((tmp_path / "r.json").read_bytes())
    assert cod2 == {rel.arquivos[0].arquivo: codigo}
    assert interp2 == interp and rel2.codigos_fonte is None and rel2.arquivos == rel.arquivos


def test_salvar_execucao_grava_json_e_csvs_e_lista(tmp_path, rel_e_interp):
    rel, interp = rel_e_interp
    codigos = {rel.arquivos[0].arquivo: SQLI.read_text(encoding="utf-8")}
    pasta = salvar_execucao(rel, interp, codigos, tmp_path)
    assert pasta == tmp_path / rel.execucao_id
    assert {p.name for p in pasta.iterdir()} == {"relatorio.json", "relatorio.csv", "achados.csv"}
    _, interp2, cod2 = abrir_relatorio_salvo((pasta / "relatorio.json").read_bytes())
    assert interp2 == interp and cod2 == codigos
    assert "[substitui as linhas 8 a 9]" in (pasta / "achados.csv").read_text(encoding="utf-8-sig")
    (tmp_path / "lixo").mkdir()
    (tmp_path / "lixo" / "relatorio.json").write_text("nao e json", encoding="utf-8")  # ignorado
    [item] = listar_execucoes(tmp_path)
    assert item["caminho"] == pasta / "relatorio.json" and item["achados"] == 1
    assert item["modelo"] == "falso" and item["com_codigo"]


def test_prompt_v1_nao_leva_o_codigo_fonte(rel_e_interp):
    """O v1 manda o relatório inteiro: os campos de exportação não podem mudar o texto (revisão #15, cache)."""
    rel, interp = rel_e_interp
    com_tudo = com_ia(rel, interp, {rel.arquivos[0].arquivo: "class X {}"})
    assert montar_prompt(com_tudo, "v1") == montar_prompt(rel, "v1")
    assert "codigos_fonte" not in montar_prompt(rel, "v1")


# --- o que corrigir: plano no topo do JSON e colunas de correção primeiro no CSV (19/11/2026) ---

def test_json_traz_plano_de_correcao_no_topo(tmp_path, rel_e_interp):
    rel, interp = rel_e_interp
    exportar_json(rel, tmp_path / "r.json", interp)
    bruto = json.loads((tmp_path / "r.json").read_text(encoding="utf-8"))
    assert list(bruto).index("plano_de_correcao") < list(bruto).index("arquivos")
    [item] = bruto["plano_de_correcao"]
    assert item["id_achado"] == "F-0001" and item["linha"] == 9 and "executeQuery" in item["codigo_atual"]
    assert item["o_que_fazer"] == "PreparedStatement" and item["substitui_linhas"] == "8 a 9"
    assert item["codigo_corrigido"].strip().startswith("PreparedStatement")
    assert item["origem_da_sugestao"] == "IA (falso), não verificada" and item["orientacao_da_regra"]
    rel2, _, _ = abrir_relatorio_salvo((tmp_path / "r.json").read_bytes())
    assert rel2.plano_de_correcao is None and rel2.arquivos == rel.arquivos


def test_plano_sem_ia_usa_a_orientacao_da_regra(rel_e_interp):
    rel, _ = rel_e_interp
    com_codigo = com_ia(rel, None, {rel.arquivos[0].arquivo: SQLI.read_text(encoding="utf-8")})
    [item] = com_codigo.plano_de_correcao
    assert item.origem_da_sugestao == "orientação fixa da regra" and item.codigo_corrigido is None
    assert item.o_que_fazer == item.orientacao_da_regra
    assert com_ia(rel, None) is rel  # linha de comando e Benchmark: JSON sem mudança


def test_csv_traz_a_correcao_logo_depois_do_codigo(tmp_path, rel_e_interp):
    rel, interp = rel_e_interp
    exportar_csv_achados(rel, tmp_path / "a.csv", interp=interp)
    cab = (tmp_path / "a.csv").read_text(encoding="utf-8-sig").splitlines()[0].split(";")
    assert cab[:8] == ["ID", "Vulnerabilidade", "Arquivo", "Linha", "Código na linha", "Por que foi sinalizado",
                       "Correção sugerida pela IA", "Código corrigido pela IA (não verificado)"]


def test_gravar_de_novo_mantem_a_triagem(tmp_path, rel_e_interp):
    from src.leitor_achados import aplicar_edicoes, gravar, ler
    rel, interp = rel_e_interp
    pasta = salvar_execucao(rel, None, None, tmp_path)
    linhas = aplicar_edicoes(ler((pasta / "achados.csv").read_bytes()), {"F-0001": {"Situação": "confirmado",
                                                                                    "Responsável": "Ana"}})
    gravar(linhas, pasta / "achados.csv")
    salvar_execucao(rel, interp, None, tmp_path)  # pediu a explicação depois da triagem
    [l] = ler((pasta / "achados.csv").read_bytes())
    assert l["Situação"] == "confirmado" and l["Responsável"] == "Ana" and l["Explicação da IA"]
