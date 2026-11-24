"""Correções de referência dos 6 achados auditados em 19/11/2026 (prompt-correcao-vulnerabilidades.md).

Cada pasta em tests/correcoes_referencia/ tem o arquivo original (`antes.java`) e a correção (`correcao.json`:
linhas substituídas, código e imports). Verifica, sem compilar (a máquina não tem `javac`, ver pendencias.md):
1. o original tem o achado da regra;
2. a correção cabe no trecho que a IA recebe (mesma validação aplicada às respostas da IA);
3. o arquivo corrigido não tem erro de sintaxe (parser tree-sitter do projeto);
4. o scanner não sinaliza mais a regra (exceto AINDA_SINALIZADOS: validação por `if`, ver abaixo);
5. cada correção cumpre o requisito específico da auditoria.
"""

import json
from pathlib import Path

import pytest

from src.correcao import aplicar, com_imports, trecho_numerado
from src.interpretador_ia import MARGEM_TRECHO
from src.parser_java import parsear
from src.scanner import analisar_codigo

PASTA = Path(__file__).resolve().parent / "correcoes_referencia"
CASOS = sorted(p.name for p in PASTA.iterdir() if p.is_dir())

# requisito de cada item da auditoria: trechos que precisam aparecer e trechos proibidos
REQUISITOS = {
    "path001": (["== null", "getCanonicalPath() + File.separator"], []),
    "cmdi001": (["targetHost == null", "new ProcessBuilder("], ["Runtime.getRuntime().exec"]),
    "xss001": (['"&amp;"', '"&lt;"', '"&gt;"', '"&quot;"', '"&#x27;"', "== null"], ["org.owasp"]),
    "ldapi001": (["uid == null", "\\\\5c", "\\\\2a", "\\\\28", "\\\\29", "\\\\00"], []),
    "xpath001": (["setXPathVariableResolver(", "getLocalPart()", "== null"], ["MapVariableResolver"]),
    "crypto001": (["new byte[12]", "SecureRandom", "new GCMParameterSpec(128, iv)",
                   "cipher.init(Cipher.ENCRYPT_MODE, key, gcmSpec)"], ['"DES']),
}


# A defesa destes dois é uma validação com `if` (lista permitida; caminho canônico). O motor é linear e não reconhece
# validação por `if` como sanitizador (limitação conhecida, #20): o achado continua, e isso NÃO indica que a correção
# esteja errada. Se o motor passar a reconhecer, este teste falha para lembrar de atualizar a lista e a documentação.
AINDA_SINALIZADOS = {"path001", "cmdi001"}


def carregar(caso):
    c = json.loads((PASTA / caso / "correcao.json").read_text(encoding="utf-8"))
    antes = (PASTA / caso / "antes.java").read_text(encoding="utf-8")
    depois = com_imports(aplicar(antes, c["linha_inicio"], c["linha_fim"], c["codigo_corrigido"]), c["imports"])
    return c, antes, depois


def test_todos_os_casos_da_auditoria_existem():
    assert set(CASOS) == set(REQUISITOS)


@pytest.mark.parametrize("caso", CASOS)
def test_original_tem_o_achado(caso):
    c, antes, _ = carregar(caso)
    assert any(x.regra == c["regra"] for x in analisar_codigo(antes).achados)


@pytest.mark.parametrize("caso", CASOS)
def test_correcao_cabe_no_trecho_enviado_a_ia(caso):
    c, antes, _ = carregar(caso)
    linha = next(x.linhas for x in analisar_codigo(antes).achados if x.regra == c["regra"])
    ini, fim, _ = trecho_numerado(antes, linha, MARGEM_TRECHO)
    assert ini <= c["linha_inicio"] <= c["linha_fim"] <= fim


@pytest.mark.parametrize("caso", CASOS)
def test_corrigido_sem_erro_de_sintaxe_e_sem_o_achado(caso):
    c, _, depois = carregar(caso)
    parsear(depois)  # levanta ErroParsing se houver erro de sintaxe
    rel = analisar_codigo(depois)
    assert rel.estado != "erro_parsing"
    sinalizado = any(x.regra == c["regra"] for x in rel.achados)
    assert sinalizado == (caso in AINDA_SINALIZADOS), (
        f"{c['regra']}: sinalizado={sinalizado}; atualize AINDA_SINALIZADOS e docs/correcoes_referencia.md")


@pytest.mark.parametrize("caso", CASOS)
def test_cumpre_o_requisito_da_auditoria(caso):
    c, _, depois = carregar(caso)
    exige, proibe = REQUISITOS[caso]
    for trecho in exige:
        assert trecho in c["codigo_corrigido"], f"falta {trecho!r}"
    for trecho in proibe:
        assert trecho not in c["codigo_corrigido"], f"não pode ter {trecho!r}"
    for imp in c["imports"]:
        assert f"import {imp};" in depois


def test_com_imports_nao_repete_e_insere_depois_dos_existentes():
    codigo = "package a;\n\nimport java.io.File;\n\nclass X {}\n"
    novo = com_imports(codigo, ["java.io.File", "java.security.SecureRandom"])
    assert novo.count("import java.io.File;") == 1
    assert novo.index("import java.security.SecureRandom;") > novo.index("import java.io.File;")
    assert com_imports("class X {}\n", ["java.util.List"]).startswith("import java.util.List;\n")
    assert com_imports(codigo, []) == codigo
