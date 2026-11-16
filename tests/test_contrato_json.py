"""Contrato do relatório JSON (issue #44): registra o comportamento atual antes das melhorias.

Garante que:
1. nenhum campo existente do relatório é removido ou renomeado (campos NOVOS são permitidos);
2. o resultado do scanner em exemplos_dev/ continua o mesmo (estado, achados e limitações por arquivo);
3. todos os relatórios e interpretações já gravados em resultados/ continuam sendo lidos.

Se uma mudança de regra alterar o resultado DE PROPÓSITO, regenere a referência e explique o motivo no commit:
    ATUALIZAR_REFERENCIA=1 python -m pytest tests/test_contrato_json.py
"""

import json
import os
from pathlib import Path

import pytest

from src.scanner import analisar_pasta
from src.schemas import (Achado, Cobertura, Explicacao, Interpretacao, Limitacao, RelatorioArquivo,
                         RelatorioExecucao)

RAIZ = Path(__file__).resolve().parent.parent
REFERENCIA = Path(__file__).resolve().parent / "referencia" / "exemplos_dev.json"

# Campos do contrato em 16/11/2026. Só podem crescer.
CAMPOS = {
    RelatorioExecucao: {"execucao_id", "iniciado_em", "versao_scanner", "versoes_regras", "entrada", "arquivos",
                        "cobertura", "limitacoes_gerais"},
    RelatorioArquivo: {"arquivo", "hash_arquivo", "estado", "regras_executadas", "achados", "limitacoes", "erro"},
    Achado: {"id", "regra", "cwe", "metodo", "linhas", "fonte", "destino", "percurso", "evidencia", "motivo"},
    Limitacao: {"regra", "metodo", "linha", "motivo"},
    Cobertura: {"total", "concluido", "parcial", "erro_parsing", "nao_suportado", "erro_interno"},
    Explicacao: {"id_achado", "explicacao", "correcao_sugerida"},
    Interpretacao: {"status", "modelo", "explicacoes", "rejeitadas", "erro", "tempo_s", "tentativas", "prompt",
                    "saida_bruta"},
}


@pytest.mark.parametrize("modelo", CAMPOS, ids=lambda m: m.__name__)
def test_nenhum_campo_removido_ou_renomeado(modelo):
    faltando = CAMPOS[modelo] - set(modelo.model_fields)
    assert not faltando, f"{modelo.__name__} perdeu campos do contrato: {sorted(faltando)}"


@pytest.mark.parametrize("modelo", CAMPOS, ids=lambda m: m.__name__)
def test_campos_novos_sao_opcionais(modelo):
    """Um JSON gravado antes de um campo novo existir precisa continuar válido."""
    novos = set(modelo.model_fields) - CAMPOS[modelo]
    obrigatorios = [c for c in novos if modelo.model_fields[c].is_required()]
    assert not obrigatorios, f"campos novos de {modelo.__name__} precisam de valor padrão: {obrigatorios}"


def resumo_exemplos() -> dict:
    """Resultado do scanner em exemplos_dev/, sem campos voláteis (data, hash, que muda com o fim de linha)."""
    rel = analisar_pasta(RAIZ / "exemplos_dev")
    prefixo = (RAIZ / "exemplos_dev").as_posix() + "/"
    return {
        "versoes_regras": rel.versoes_regras,
        "cobertura": rel.cobertura.model_dump(),
        "arquivos": {
            a.arquivo.removeprefix(prefixo): {
                "estado": a.estado,
                # só os campos do contrato: campos novos não quebram a comparação
                "achados": [x.model_dump(include=CAMPOS[Achado]) for x in a.achados],
                "limitacoes": [l.model_dump(include=CAMPOS[Limitacao]) for l in a.limitacoes],
                "tem_erro": a.erro is not None,
            }
            for a in rel.arquivos
        },
    }


def test_resultado_em_exemplos_dev_nao_mudou():
    atual = resumo_exemplos()
    if os.environ.get("ATUALIZAR_REFERENCIA") == "1" or not REFERENCIA.exists():
        REFERENCIA.parent.mkdir(exist_ok=True)
        REFERENCIA.write_text(json.dumps(atual, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        pytest.skip("referência gravada; confira o diff antes de commitar")
    esperado = json.loads(REFERENCIA.read_text(encoding="utf-8"))
    assert atual["versoes_regras"] == esperado["versoes_regras"]
    assert atual["cobertura"] == esperado["cobertura"]
    assert atual["arquivos"].keys() == esperado["arquivos"].keys()
    for nome, arq in esperado["arquivos"].items():
        assert atual["arquivos"][nome] == arq, f"resultado mudou em {nome}"


GRAVADOS = sorted(RAIZ.glob("resultados/**/relatorio.json"))
INTERPRETACOES = sorted(RAIZ.glob("resultados/**/interpretacoes/*.json")) + sorted(
    RAIZ.glob("resultados/2026-11-03_piloto_ia/*.json"))


@pytest.mark.parametrize("caminho", GRAVADOS, ids=lambda p: p.parent.name)
def test_relatorios_gravados_continuam_validos(caminho):
    RelatorioExecucao.model_validate_json(caminho.read_text(encoding="utf-8"))


@pytest.mark.parametrize("caminho", INTERPRETACOES, ids=lambda p: f"{p.parent.parent.name}/{p.name}")
def test_interpretacoes_gravadas_continuam_validas(caminho):
    Interpretacao.model_validate_json(caminho.read_text(encoding="utf-8"))
