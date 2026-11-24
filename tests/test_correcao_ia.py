"""Prompt v2 com código corrigido (issue #46). IA simulada por respostas fixas: sem rede nem chave."""

import json
from pathlib import Path

import pytest

from src.correcao import aplicar, diff, trecho_numerado
from src.entrada import analisar_textos
from src.interpretador_ia import INSTRUCAO, INSTRUCAO_V2, interpretar, montar_prompt
from src.relatorio import linhas_achados
from src.scanner import analisar_codigo, analisar_pasta

EX = Path(__file__).resolve().parent.parent / "exemplos_dev"
SQLI = EX / "01_concatenado.java"
MD5 = EX / "hash001" / "01_md5.java"

# Correções escritas à mão (o que se espera de uma boa resposta da IA), para os exemplos vulneráveis.
CORRECAO_SQLI = dict(linha_inicio=6, linha_fim=9, codigo_corrigido=(
    "    public void buscar(HttpServletRequest request, Connection conn) throws SQLException {\n"
    "        String id = request.getParameter(\"id\");\n"
    "        PreparedStatement ps = conn.prepareStatement(\"SELECT * FROM users WHERE id = ?\");\n"
    "        ps.setString(1, id);\n"
    "        ps.executeQuery();"))
CORRECAO_MD5 = dict(linha_inicio=6, linha_fim=6, codigo_corrigido=(
    "        MessageDigest md = MessageDigest.getInstance(\"SHA-256\");"))


def responder(*itens):
    """Cliente falso que devolve as explicações dadas (dicts com id_achado e campos extras)."""
    corpo = json.dumps({"explicacoes": [{"explicacao": "x", "correcao_sugerida": "y", **i} for i in itens]})
    return lambda prompt: corpo


# --- v1 preservado (a revisão humana #15 depende dele) ---

REVISAO = EX.parent / "resultados" / "2026-11-04_revisao_ia"


def test_prompt_v1_nao_mudou():
    """O v1 tem de ser idêntico ao prompt gravado nas interpretações reais da revisão humana (#15)."""
    gravada = json.loads(sorted((REVISAO / "interpretacoes").glob("*.json"))[0].read_text(encoding="utf-8"))
    relatorio = gravada["prompt"].split("\n\nRELATÓRIO:\n", 1)[1]
    assert gravada["prompt"] == f"{INSTRUCAO}\n\nRELATÓRIO:\n{relatorio}", \
        "o prompt v1 não pode mudar: as explicações da revisão humana (#15) foram geradas com ele"
    rel = analisar_pasta(SQLI)
    assert montar_prompt(rel) == f"{INSTRUCAO}\n\nRELATÓRIO:\n{rel.model_dump_json(indent=2, exclude={'interpretacao_ia', 'codigos_fonte', 'plano_de_correcao'})}"
    assert "interpretacao_ia" not in montar_prompt(rel) and "codigos_fonte" not in montar_prompt(rel)  # campos de exportação fora do v1


def test_v1_descarta_codigo_e_registra_versao():
    rel = analisar_pasta(SQLI)
    r = interpretar(rel, responder({"id_achado": "F-0001", **CORRECAO_SQLI}), "fake", versao_prompt="v1")
    assert r.versao_prompt == "v1" and r.explicacoes[0].codigo_corrigido is None


def test_versao_desconhecida():
    with pytest.raises(ValueError, match="v9"):
        montar_prompt(analisar_pasta(SQLI), "v9")


# --- prompt v2 ---

def test_prompt_v2_tem_trecho_numerado_orientacao_e_limites():
    p = montar_prompt(analisar_pasta(SQLI), "v2")
    assert p.startswith(INSTRUCAO_V2)
    assert "ACHADO F-0001" in p and "TRECHO (linhas 2 a 11):" in p
    assert " 9 |         stmt.executeQuery(sql);" in p
    assert "PreparedStatement" in p  # orientação fixa da regra (guia.py)
    assert "exploits" in p and "SQL Injection" in p


def test_prompt_v2_vale_para_regra_de_padrao():
    p = montar_prompt(analisar_pasta(MD5), "v2")
    assert '"regra": "HASH001"' in p and "SHA-256" in p and '6 |         MessageDigest md' in p


def test_v2_usa_codigo_em_memoria_quando_o_arquivo_nao_existe():
    """Interface: os arquivos enviados não estão no disco; o código vem de `codigos`."""
    codigos = {"enviado/Busca.java": SQLI.read_text(encoding="utf-8")}
    rel = analisar_textos(codigos)
    assert "TRECHO (linhas 2 a 11):" in montar_prompt(rel, "v2", codigos)
    assert "código indisponível" in montar_prompt(rel, "v2")


def test_codigo_corrigido_valido_e_aceito():
    rel = analisar_pasta(SQLI)
    r = interpretar(rel, responder({"id_achado": "F-0001", **CORRECAO_SQLI}), "fake")
    assert r.status == "ok" and r.versao_prompt == "v3"
    e = r.explicacoes[0]
    assert (e.linha_inicio, e.linha_fim) == (6, 9) and "prepareStatement" in e.codigo_corrigido


@pytest.mark.parametrize("linhas, motivo", [
    (dict(linha_inicio=1, linha_fim=9), "fora do trecho"),  # linha 1 não foi enviada (trecho 2-11)
    (dict(linha_inicio=9, linha_fim=6), "fora do trecho"),  # intervalo invertido
    (dict(), "sem linha_inicio"),
])
def test_codigo_fora_do_trecho_e_descartado_mas_a_explicacao_fica(linhas, motivo):
    rel = analisar_pasta(SQLI)
    r = interpretar(rel, responder({"id_achado": "F-0001", "codigo_corrigido": "x();", **linhas}), "fake")
    assert r.status == "parcial" and any(motivo in m for m in r.rejeitadas)
    e = r.explicacoes[0]
    assert e.explicacao == "x" and e.codigo_corrigido is None and e.linha_inicio is None


def test_codigo_vazio_vira_sem_codigo():
    r = interpretar(analisar_pasta(SQLI), responder({"id_achado": "F-0001", "codigo_corrigido": "  "}), "fake")
    assert r.status == "ok" and r.explicacoes[0].codigo_corrigido is None


def test_ids_inventados_continuam_rejeitados_no_v2():
    r = interpretar(analisar_pasta(SQLI), responder({"id_achado": "F-0001"}, {"id_achado": "F-0042"}), "fake")
    assert r.status == "parcial" and any("inexistente: F-0042" in m for m in r.rejeitadas)


# --- aplicar a correção numa cópia ---

@pytest.mark.parametrize("arquivo, correcao, regra", [(SQLI, CORRECAO_SQLI, "SQLI001"),
                                                      (MD5, CORRECAO_MD5, "HASH001")])
def test_codigo_vulneravel_e_corrigido(arquivo, correcao, regra):
    """Exemplo vulnerável tem o achado; a versão corrigida (aplicada numa cópia) não tem mais."""
    original = arquivo.read_text(encoding="utf-8")
    assert [a.regra for a in analisar_codigo(original, regras=[regra]).achados] == [regra]
    corrigido = aplicar(original, correcao["linha_inicio"], correcao["linha_fim"], correcao["codigo_corrigido"])
    depois = analisar_codigo(corrigido, regras=[regra])
    assert depois.estado == "concluido" and depois.achados == []
    assert arquivo.read_text(encoding="utf-8") == original  # o arquivo original não foi tocado


def test_aplicar_preserva_o_resto_e_recusa_intervalo_invalido():
    codigo = "a\nb\nc\nd\n"
    assert aplicar(codigo, 2, 3, "X\nY\nZ") == "a\nX\nY\nZ\nd\n"
    assert aplicar("a\r\nb\r\n", 1, 1, "X") == "X\r\nb\r\n"
    with pytest.raises(ValueError):
        aplicar(codigo, 3, 9, "X")


def test_diff_unificado():
    d = diff("a\nb\nc\n", "a\nB\nc\n", "X.java")
    assert "--- a/X.java" in d and "-b" in d and "+B" in d


def test_trecho_numerado_respeita_o_arquivo():
    ini, fim, t = trecho_numerado("l1\nl2\nl3", [2], margem=5)
    assert (ini, fim) == (1, 3) and t.splitlines()[1] == "2 | l2"


# --- planilha ---

def test_planilha_mostra_codigo_corrigido():
    rel = analisar_pasta(SQLI)
    interp = interpretar(rel, responder({"id_achado": "F-0001", **CORRECAO_SQLI}), "fake")
    linha = linhas_achados(rel, interp=interp)[0]
    assert linha["Código corrigido pela IA (não verificado)"].startswith("[substitui as linhas 6 a 9]\n")
