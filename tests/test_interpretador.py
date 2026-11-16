import json
from pathlib import Path

from src.interpretador_ia import interpretar
from src.scanner import analisar_pasta

EX = Path(__file__).resolve().parent.parent / "exemplos_dev"


def relatorio():
    return analisar_pasta(EX, ["SQLI001"])  # isola a SQLI001 das demais regras


def resposta(*ids):
    return json.dumps({"explicacoes": [{"id_achado": i, "explicacao": "x"} for i in ids]})


def test_resposta_valida():
    rel = relatorio()
    r = interpretar(rel, lambda p: resposta("F-0001"), "fake")
    assert r.status == "ok" and [e.id_achado for e in r.explicacoes] == ["F-0001"]


def test_rejeita_ids_inventados_e_duplicados():
    rel = relatorio()
    r = interpretar(rel, lambda p: resposta("F-0001", "F-0001", "F-9999"), "fake")
    assert r.status == "parcial"
    assert len(r.explicacoes) == 1
    assert any("duplicado" in m for m in r.rejeitadas) and any("inexistente" in m for m in r.rejeitadas)


def test_falha_da_api_mantem_relatorio():
    rel = relatorio()
    antes = rel.model_dump_json()

    def quebra(p):
        raise TimeoutError("api fora")

    r = interpretar(rel, quebra, "fake", tentativas=2, espera_s=0)
    assert r.status == "falha" and r.tentativas == 2 and "TimeoutError" in r.erro
    assert rel.model_dump_json() == antes


def test_json_fora_do_formato_vira_falha():
    r = interpretar(relatorio(), lambda p: "não é json", "fake", tentativas=1)
    assert r.status == "falha" and "inválida" in r.erro


def test_sem_achados_nao_chama_a_ia():
    rel = analisar_pasta(EX / "03_constante.java")

    def proibido(p):
        raise AssertionError("não deveria chamar")

    assert interpretar(rel, proibido, "fake").status == "ok"


def test_cota_esgotada_nao_repete():
    chamadas = []

    def cota(p):
        chamadas.append(1)
        raise RuntimeError("429 RESOURCE_EXHAUSTED: quota")

    r = interpretar(relatorio(), cota, "fake", tentativas=3, espera_s=0)
    assert r.status == "falha" and r.tentativas == 1 and len(chamadas) == 1


def test_prazo_estourado_nao_repete():
    """504 DEADLINE_EXCEEDED: repetir multiplicaria uma espera de minutos (16/11/2026)."""
    chamadas = []

    def lento(p):
        chamadas.append(1)
        raise RuntimeError("504 DEADLINE_EXCEEDED. Deadline expired before operation could complete.")

    r = interpretar(relatorio(), lento, "fake", tentativas=3, espera_s=0)
    assert r.status == "falha" and r.tentativas == 1 and len(chamadas) == 1
