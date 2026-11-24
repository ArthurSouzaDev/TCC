"""Prompt v3 (19/11/2026, auditoria prompt-correcao-vulnerabilidades.md): exigências de compilação, diretriz por
regra, imports e avisos de dependência externa."""

import json
from pathlib import Path

from src.correcao import aplicar, com_imports
from src.interpretador_ia import INSTRUCAO_V2, INSTRUCAO_V3, interpretar, montar_prompt
from src.regras.guia import GUIA
from src.relatorio import com_ia, linhas_achados
from src.scanner import analisar_pasta

EX = Path(__file__).resolve().parent.parent / "exemplos_dev"
SQLI = EX / "01_concatenado.java"
DES = EX / "crypto001" / "01_des.java"


def responder(**item):
    corpo = json.dumps({"explicacoes": [{"id_achado": "F-0001", "explicacao": "x", "correcao_sugerida": "y",
                                         **item}]})
    return lambda prompt: corpo


def test_v3_e_o_padrao_e_o_v2_nao_mudou():
    rel = analisar_pasta(SQLI)
    assert interpretar(rel, responder(), "m").versao_prompt == "v3"
    assert montar_prompt(rel, "v2").startswith(INSTRUCAO_V2) and "diretriz_de_correcao" not in montar_prompt(rel, "v2")
    for exigencia in ("Java 17", "bibliotecas externas", "imports", "null", "falham fechadas"):
        assert exigencia in INSTRUCAO_V3 and exigencia not in INSTRUCAO_V2


def test_diretriz_das_seis_regras_auditadas_vai_no_prompt():
    for regra in ("PATH001", "CMDI001", "XSS001", "LDAPI001", "XPATH001", "CRYPTO001"):
        assert GUIA[regra].get("diretriz_ia"), regra
    p = montar_prompt(analisar_pasta(DES), "v3")
    assert '"diretriz_de_correcao"' in p and "GCMParameterSpec(128, iv)" in p


def test_orientacao_fixa_sem_biblioteca_obrigatoria_e_com_os_pontos_da_auditoria():
    assert "File.separator" in GUIA["PATH001"]["como_corrigir"]
    assert "RFC 4515" in GUIA["LDAPI001"]["como_corrigir"]
    assert "GCMParameterSpec" in GUIA["CRYPTO001"]["como_corrigir"]
    assert "Java puro" in GUIA["XSS001"]["como_corrigir"]


CORRECAO_DES = dict(linha_inicio=6, linha_fim=6, codigo_corrigido=(
    '        Cipher c = Cipher.getInstance("AES/GCM/NoPadding");'))


def test_imports_normalizados_e_invalidos_descartados():
    rel = analisar_pasta(DES)
    r = interpretar(rel, responder(**CORRECAO_DES, imports=[
        "import javax.crypto.spec.GCMParameterSpec;", "java.security.SecureRandom", "java.security.SecureRandom",
        "isso não é import"]), "m")
    e = r.explicacoes[0]
    assert e.imports == ["javax.crypto.spec.GCMParameterSpec", "java.security.SecureRandom"]
    assert any("import inválido" in m for m in r.rejeitadas) and r.status == "parcial"


def test_imports_somem_quando_o_codigo_e_descartado():
    rel = analisar_pasta(DES)
    r = interpretar(rel, responder(codigo_corrigido="x();", linha_inicio=90, linha_fim=91,
                                   imports=["java.util.List"]), "m")
    assert r.explicacoes[0].codigo_corrigido is None and r.explicacoes[0].imports == []


def test_aviso_de_biblioteca_externa_nao_invalida_a_resposta():
    rel = analisar_pasta(SQLI)
    codigo = "        String sql = org.owasp.encoder.Encode.forHtml(id);\n        stmt.executeQuery(sql);"
    r = interpretar(rel, responder(codigo_corrigido=codigo, linha_inicio=8, linha_fim=9,
                                   imports=["org.apache.commons.text.StringEscapeUtils", "java.sql.Statement"]), "m")
    assert r.status == "ok" and r.explicacoes[0].codigo_corrigido
    [aviso] = r.avisos
    assert "org.owasp.encoder.Encode" in aviso and "org.apache.commons.text.StringEscapeUtils" in aviso
    assert "java.sql" not in aviso


def test_sem_aviso_para_api_padrao():
    rel = analisar_pasta(DES)
    r = interpretar(rel, responder(**CORRECAO_DES, imports=["javax.crypto.spec.GCMParameterSpec"]), "m")
    assert r.avisos == []


def test_imports_aparecem_no_csv_no_plano_e_no_diff():
    rel = analisar_pasta(DES)
    interp = interpretar(rel, responder(**CORRECAO_DES, imports=["javax.crypto.spec.GCMParameterSpec"]), "m")
    [linha] = linhas_achados(rel, interp=interp)
    assert linha["Imports necessários (IA)"] == "javax.crypto.spec.GCMParameterSpec"
    [item] = com_ia(rel, interp).plano_de_correcao
    assert item.imports_necessarios == ["javax.crypto.spec.GCMParameterSpec"]
    original = DES.read_text(encoding="utf-8")
    novo = com_imports(aplicar(original, 6, 6, CORRECAO_DES["codigo_corrigido"]), item.imports_necessarios)
    assert "import javax.crypto.spec.GCMParameterSpec;" in novo


def test_reforco_apos_piloto_real_dofinal_uma_vez():
    """Piloto real de 19/11: a IA chamou cipher.doFinal duas vezes (IllegalStateException no GCM)."""
    assert "doFinal" in INSTRUCAO_V3 and "UMA vez" in GUIA["CRYPTO001"]["diretriz_ia"]
