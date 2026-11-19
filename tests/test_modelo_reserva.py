"""Modelo reserva (GEMINI_MODEL_RESERVA, 19/11/2026): usado só quando o principal falha, e sempre registrado."""

import json
from pathlib import Path

from streamlit.testing.v1 import AppTest

from src import llm
from src.interpretador_ia import cliente_reserva, interpretar
from src.scanner import analisar_pasta

SQLI = Path(__file__).resolve().parent.parent / "exemplos_dev" / "01_concatenado.java"
OK = json.dumps({"explicacoes": [{"id_achado": "F-0001", "explicacao": "Resposta da reserva."}]})


def falha(msg):
    def cliente(prompt):
        chamadas.append(msg)
        raise RuntimeError(msg)
    return cliente


chamadas: list[str] = []


def test_principal_ok_nao_chama_a_reserva():
    usados = []
    rel = analisar_pasta(SQLI)
    interp = interpretar(rel, lambda p: usados.append("p") or OK, "principal",
                         reserva=(lambda p: usados.append("r") or OK, "reserva"))
    assert interp.status == "ok" and interp.modelo == "principal" and usados == ["p"]
    assert interp.falha_modelo_principal is None


def test_principal_sobrecarregado_vai_direto_para_a_reserva():
    chamadas.clear()
    rel = analisar_pasta(SQLI)
    interp = interpretar(rel, falha("503 UNAVAILABLE high demand"), "principal",
                         reserva=(lambda p: OK, "reserva"), esperas_sobrecarga=(99.0,))  # 99 s: não pode esperar
    assert interp.status == "ok" and interp.modelo == "reserva"
    assert interp.falha_modelo_principal.startswith("principal: RuntimeError: 503")
    assert chamadas == ["503 UNAVAILABLE high demand"] and interp.tentativas == 2
    assert interp.explicacoes[0].explicacao == "Resposta da reserva."


def test_cota_e_resposta_invalida_tambem_usam_a_reserva():
    rel = analisar_pasta(SQLI)
    assert interpretar(rel, falha("429 RESOURCE_EXHAUSTED"), "p", reserva=(lambda p: OK, "r")).modelo == "r"
    assert interpretar(rel, lambda p: "lixo", "p", tentativas=1, espera_s=0,
                       reserva=(lambda p: OK, "r")).modelo == "r"


def test_os_dois_falham():
    rel = analisar_pasta(SQLI)
    interp = interpretar(rel, falha("504 DEADLINE_EXCEEDED"), "p",
                         reserva=(falha("429 RESOURCE_EXHAUSTED"), "r"))
    assert interp.status == "falha" and interp.modelo == "r" and "429" in interp.erro
    assert "504" in interp.falha_modelo_principal


def test_sem_reserva_comportamento_antigo():
    chamadas.clear()
    rel = analisar_pasta(SQLI)
    interp = interpretar(rel, falha("504 DEADLINE_EXCEEDED"), "p")
    assert interp.status == "falha" and interp.falha_modelo_principal is None and len(chamadas) == 1


def test_cliente_reserva_le_o_env(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "x")
    monkeypatch.setenv("GEMINI_MODEL", "gemini-3.5-flash-lite")
    monkeypatch.setenv("LLM_PROVIDER", "gemini")
    monkeypatch.delenv("GEMINI_MODEL_RESERVA", raising=False)
    assert cliente_reserva() is None
    monkeypatch.setenv("GEMINI_MODEL_RESERVA", "gemini-3.5-flash-lite")  # igual ao principal: sem reserva
    assert cliente_reserva() is None
    monkeypatch.setenv("GEMINI_MODEL_RESERVA", "gemini-3.1-flash-lite")
    _, modelo = cliente_reserva()
    assert modelo == "gemini-3.1-flash-lite"
    assert cliente_reserva(llm.DesligadoProvider()) is None


def test_provedor_sem_parametro_modelo_fica_sem_reserva(monkeypatch):
    class SemModelo:
        nome, modelo = "x", "x-1"

        def gerar_json(self, prompt, schema=None):
            return OK

    monkeypatch.setenv("GEMINI_MODEL_RESERVA", "outro")
    assert cliente_reserva(SemModelo()) is None


def test_interface_avisa_quando_a_reserva_respondeu(monkeypatch, tmp_path):
    class Falso:
        nome = "falso"

        def __init__(self, modelo=None):
            self.modelo = modelo or "principal-1"

        def gerar_json(self, prompt, schema=None):
            if self.modelo == "principal-1":
                raise RuntimeError("503 UNAVAILABLE")
            return OK

    monkeypatch.setitem(llm.PROVEDORES, "falso", Falso)
    monkeypatch.setenv("LLM_PROVIDER", "falso")
    monkeypatch.setenv("GEMINI_MODEL_RESERVA", "reserva-1")
    monkeypatch.setenv("LLM_CACHE_DIR", str(tmp_path / "cache"))
    monkeypatch.setenv("EXECUCOES_DIR", str(tmp_path / "execucoes"))
    at = AppTest.from_file("../app.py", default_timeout=30).run()
    next(b for b in at.button if b.label.startswith("Executar scanner")).click().run()
    next(b for b in at.button if b.label.startswith("Pedir explicação")).click().run()
    assert not at.exception
    assert any("modelo reserva, `reserva-1`" in i.value for i in at.info)
    assert any("Resposta da reserva." in i.value for i in at.info)
    assert list((tmp_path / "cache").glob("*.json"))  # resposta da reserva guardada no cache dela
