"""Camada de provedores de LLM (issue #45). Nenhum teste usa rede ou chave real."""

import json
from pathlib import Path

import pytest

from src import llm
from src.interpretador_ia import cliente_do_provedor, cliente_gemini, interpretar
from src.llm import DesligadoProvider, GeminiProvider, VertexProvider, IaDesligada, como_cliente, ia_desligada, obter_provedor
from src.scanner import analisar_pasta

EX = Path(__file__).resolve().parent.parent / "exemplos_dev"


class ProvedorFalso:
    """Provedor de teste: registra o que recebeu e devolve uma explicação para F-0001."""

    nome = "falso"
    modelo = "falso-1"

    def __init__(self):
        self.recebidos = []

    def gerar_json(self, prompt, schema=None):
        self.recebidos.append((prompt, schema))
        return json.dumps({"explicacoes": [{"id_achado": "F-0001", "explicacao": "x"}]})


@pytest.fixture
def sem_config(monkeypatch):
    for v in ("LLM_PROVIDER", "GEMINI_API_KEY", "GEMINI_MODEL"):
        monkeypatch.delenv(v, raising=False)
    return monkeypatch


def test_padrao_e_gemini(sem_config):
    sem_config.setenv("GEMINI_API_KEY", "chave-falsa")
    sem_config.setenv("GEMINI_MODEL", "modelo-falso")
    p = obter_provedor()
    assert isinstance(p, GeminiProvider) and p.modelo == "modelo-falso"
    assert not ia_desligada()


def test_gemini_sem_chave_da_mensagem_clara(sem_config):
    with pytest.raises(RuntimeError, match="GEMINI_API_KEY"):
        obter_provedor()


def test_gemini_nao_conecta_ao_ser_criado(sem_config):
    """Criar o provedor não chama a rede nem importa o SDK; só a primeira geração faz isso."""
    p = GeminiProvider(modelo="m", chave="c")
    assert p._api is None


def test_ia_desligada_nao_envia_nada(sem_config):
    sem_config.setenv("LLM_PROVIDER", "nenhum")
    assert ia_desligada()
    p = obter_provedor()
    assert isinstance(p, DesligadoProvider)
    with pytest.raises(IaDesligada):
        p.gerar_json("código confidencial")
    with pytest.raises(IaDesligada):
        cliente_do_provedor()


def test_nome_ignora_maiusculas_e_espacos(sem_config):
    sem_config.setenv("LLM_PROVIDER", "  Nenhum ")
    assert ia_desligada() and isinstance(obter_provedor(), DesligadoProvider)


def test_provedor_desconhecido(sem_config):
    sem_config.setenv("LLM_PROVIDER", "openai")
    with pytest.raises(ValueError, match="desconhecido.*gemini, vertex, nenhum"):
        obter_provedor()


def test_novo_provedor_entra_sem_mudar_o_interpretador(sem_config):
    falso = ProvedorFalso()
    sem_config.setitem(llm.PROVEDORES, "falso", lambda: falso)
    sem_config.setenv("LLM_PROVIDER", "falso")
    cliente, modelo = cliente_do_provedor()
    rel = analisar_pasta(EX, ["SQLI001"])
    r = interpretar(rel, cliente, modelo)
    assert r.status == "ok" and r.modelo == "falso-1"
    prompt, schema = falso.recebidos[0]
    assert "F-0001" in prompt and schema is None  # v2 não envia schema à API (504 com schema, #46)


def test_como_cliente_repassa_o_schema():
    falso = ProvedorFalso()
    como_cliente(falso, {"type": "OBJECT"})("p")
    assert falso.recebidos == [("p", {"type": "OBJECT"})]


def test_cliente_gemini_continua_existindo(sem_config):
    """Compatibilidade com tools/revisao_ia.py: sempre Gemini, mesmo com LLM_PROVIDER diferente."""
    sem_config.setenv("LLM_PROVIDER", "nenhum")
    sem_config.setenv("GEMINI_API_KEY", "c")
    sem_config.setenv("GEMINI_MODEL", "m")
    cliente, modelo = cliente_gemini()
    assert callable(cliente) and modelo == "m"


def test_vertex_usa_projeto_sem_chave(sem_config):
    """Vertex AI (créditos do Google Cloud, #25): autentica por ADC; nenhuma chave no .env nem no código."""
    sem_config.setenv("LLM_PROVIDER", "vertex")
    sem_config.setenv("GOOGLE_CLOUD_PROJECT", "meu-projeto")
    sem_config.setenv("GEMINI_MODEL", "gemini-3.5-flash")
    sem_config.delenv("GOOGLE_CLOUD_LOCATION", raising=False)
    p = obter_provedor()
    assert isinstance(p, VertexProvider) and p.modelo == "gemini-3.5-flash"
    assert (p._projeto, p._local, p._api) == ("meu-projeto", "global", None)  # não conecta ao ser criado


def test_vertex_sem_projeto_da_mensagem_clara(sem_config):
    sem_config.setenv("LLM_PROVIDER", "vertex")
    with pytest.raises(RuntimeError, match="GOOGLE_CLOUD_PROJECT.*gcloud auth application-default login"):
        obter_provedor()


def test_timeout_padrao_e_configuravel(sem_config):
    """504 DEADLINE_EXCEEDED com 30 s no prompt v2: o prazo virou configurável (LLM_TIMEOUT_S)."""
    assert GeminiProvider(modelo="m", chave="c")._timeout_ms == int(llm.TIMEOUT_PADRAO_S * 1000)
    sem_config.setenv("LLM_TIMEOUT_S", "45")
    assert GeminiProvider(modelo="m", chave="c")._timeout_ms == 45_000
    assert GeminiProvider(modelo="m", chave="c", timeout_s=10)._timeout_ms == 10_000  # argumento explícito vence
    sem_config.setenv("LLM_TIMEOUT_S", "rapido")
    with pytest.raises(ValueError, match="LLM_TIMEOUT_S"):
        GeminiProvider(modelo="m", chave="c")
