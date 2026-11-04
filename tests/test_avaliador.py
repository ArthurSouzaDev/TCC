import pytest

from src.avaliador import Metricas, carregar_gabarito, contar


def test_exemplo_3_1_4_2_do_roadmap():
    m = Metricas(tp=3, fp=1, tn=4, fn=2, total_planejado=10)
    assert m.precisao == pytest.approx(0.75)
    assert m.recall == pytest.approx(0.6)
    assert m.f1 == pytest.approx(2 * 0.75 * 0.6 / 1.35)
    assert m.taxa_fp == pytest.approx(0.2)
    assert m.cobertura == pytest.approx(1.0)


def test_contagem_exclui_parciais_da_matriz_e_da_cobertura():
    gabarito = {"a": True, "b": True, "c": False, "d": False, "e": True}
    previsto = {
        "a": (True, True),    # TP
        "b": (False, True),   # FN
        "c": (True, False),   # FP (achado em arquivo parcial ainda é positivo)
        "d": (False, False),  # parcial sem achado: não avaliado
        # "e" ausente: só cobertura
    }
    m = contar(previsto, gabarito)
    assert (m.tp, m.fp, m.tn, m.fn) == (1, 1, 0, 1)
    assert m.cobertura == pytest.approx(3 / 5)


def test_divisao_por_zero_vira_none():
    m = Metricas(0, 0, 0, 0, 0)
    assert m.precisao is None and m.recall is None and m.f1 is None and m.cobertura is None


def test_carregar_gabarito_filtra_cwe(tmp_path):
    f = tmp_path / "exp.csv"
    f.write_text(
        "# test name, category, real vulnerability, cwe, Benchmark version: 1.2beta\n"
        "BenchmarkTest00001,pathtraver,true,22\n"
        "BenchmarkTest00002,sqli,true,89\n"
        "BenchmarkTest00003,sqli,false,89\n",
        encoding="utf-8",
    )
    assert carregar_gabarito(f) == {"BenchmarkTest00002": True, "BenchmarkTest00003": False}
