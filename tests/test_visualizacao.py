import csv
import json

from streamlit.testing.v1 import AppTest

from src.visualizacao import (CAMPOS_HUMANOS, carregar_casos, carregar_metricas, completa, resumo_avaliacoes,
                              salvar_avaliacao, trecho_codigo)

COLS = ["caso", "regra", "id_achado", "linhas", "evidencia", "motivo_scanner", "arquivo_para_conferir", "status_ia",
        "explicacao_ia", "correcao_sugerida_ia", "verif_auto_ids_validos", "verif_auto_linhas_citadas_existem",
        *CAMPOS_HUMANOS]


def _planilha(pasta, linhas):
    with (pasta / "planilha_revisao.csv").open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=COLS)
        w.writeheader()
        w.writerows({c: l.get(c, "") for c in COLS} for l in linhas)


def test_avaliacao_salva_em_arquivo_separado_e_tem_prioridade(tmp_path):
    _planilha(tmp_path, [
        {"caso": "T1", "id_achado": "F-0001", "status_ia": "ok", "fidelidade": "parcialmente"},
        {"caso": "T2", "id_achado": "F-0001", "status_ia": "falha"},
    ])
    casos = carregar_casos(tmp_path)
    assert casos[0]["avaliacao"]["fidelidade"] == "parcialmente"  # valor do Excel aproveitado
    v = {"fidelidade": "atende", "correcao_tecnica": "atende", "informacoes_inventadas": "não atende",
         "clareza": "parcialmente", "justificativa": "ok", "revisor": "A"}
    salvar_avaliacao(tmp_path, "T1", "F-0001", v)
    salvar_avaliacao(tmp_path, "T1", "F-0001", {**v, "clareza": "atende"})  # atualiza, não duplica
    with (tmp_path / "avaliacao_humana.csv").open(encoding="utf-8-sig") as f:
        assert len(list(csv.DictReader(f))) == 1
    _planilha(tmp_path, [{"caso": "T1", "id_achado": "F-0001", "status_ia": "ok"}])  # revisao_ia.py regerou
    casos = carregar_casos(tmp_path)
    assert casos[0]["avaliacao"]["clareza"] == "atende" and completa(casos[0]["avaliacao"])
    assert resumo_avaliacoes(casos)["informacoes_inventadas"]["não atende"] == 1


def test_trecho_codigo_marca_linhas(tmp_path):
    arq = tmp_path / "A.java"
    arq.write_text("\n".join(f"linha{i}" for i in range(1, 31)), encoding="utf-8")
    t = trecho_codigo(arq, [15], margem=2)
    assert t.splitlines() == [f"{'►' if n == 15 else ' '} {n:4d}  linha{n}" for n in range(13, 18)]
    assert trecho_codigo(tmp_path / "nao_existe.java", [1]) is None


def test_carregar_metricas(tmp_path):
    for nome, m in [("2026-11-03_hash001_avaliacao_final", {"cwe": 328, "regras": ["HASH001"]}),
                    ("2026-11-03_cmdi001_piloto_v1", {"cwe": 78, "regras": ["CMDI001"]}),
                    ("2026-11-03_avaliacao_final", {})]:
        (tmp_path / nome).mkdir()
        base = {"semente": 1, "amostra": ["a", "b"], "TP": 1, "FP": 0, "TN": 1, "FN": 0, "avaliados": 2,
                "cobertura": 1.0, "precisao": 1.0, "recall": 1.0, "f1": 1.0, "taxa_fp": 0.0}
        (tmp_path / nome / "metricas.json").write_text(json.dumps({**base, **m}), encoding="utf-8")
    por_pasta = {l["pasta"]: l for l in carregar_metricas(tmp_path)}
    assert por_pasta["2026-11-03_hash001_avaliacao_final"]["tipo"] == "padrão"
    assert por_pasta["2026-11-03_cmdi001_piloto_v1"]["descartada"]
    assert por_pasta["2026-11-03_avaliacao_final"]["regra"] == "SQLI001"


def test_paginas_abrem_sem_erro():
    for pagina in ["../pages/1_Benchmark_-_Revisão_da_IA.py", "../pages/2_Benchmark_-_Resultados.py"]:
        at = AppTest.from_file(pagina, default_timeout=30).run()
        assert not at.exception, pagina
