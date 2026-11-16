"""Provedores de LLM: de onde vem a resposta da IA. Issue #45.

O interpretador continua recebendo um "cliente" (prompt -> texto JSON), como antes; um provedor é só a forma
organizada de criar esse cliente. Escolha por variável de ambiente (ou `.env`):

    LLM_PROVIDER=gemini   (padrão; orientação do professor) -> usa GEMINI_API_KEY e GEMINI_MODEL
    LLM_PROVIDER=vertex   -> o mesmo Gemini pelo Google Cloud (créditos do GCP), login por gcloud, sem chave
    LLM_PROVIDER=nenhum   -> IA desligada: nada é enviado para fora da máquina

Outros provedores (Claude, modelo local) entram aqui como novas classes registradas em PROVEDORES,
sem mudar o interpretador, a interface nem as regras.
"""

from __future__ import annotations

import os
from collections.abc import Callable
from typing import Protocol

PADRAO = "gemini"
# Tempo máximo de uma chamada. A API do Gemini usa esse valor também como prazo no servidor: se for curto,
# a resposta é 504 DEADLINE_EXCEEDED. O prompt v2 (código corrigido) demora bem mais que o v1. Ver decisoes.md.
TIMEOUT_PADRAO_S = 180.0


def timeout_configurado() -> float:
    """LLM_TIMEOUT_S do ambiente/.env (segundos), ou TIMEOUT_PADRAO_S."""
    try:
        return float(os.environ.get("LLM_TIMEOUT_S") or TIMEOUT_PADRAO_S)
    except ValueError:
        raise ValueError("LLM_TIMEOUT_S precisa ser um número de segundos") from None


class IaDesligada(RuntimeError):
    """A IA foi desligada pela configuração (LLM_PROVIDER=nenhum)."""


class LlmProvider(Protocol):
    nome: str  # "gemini", "nenhum"...
    modelo: str  # gravado em cada interpretação

    def gerar_json(self, prompt: str, schema: dict | None = None) -> str:
        """Envia o prompt e devolve o texto JSON bruto (a validação é feita por quem chama)."""


class GeminiProvider:
    """Google Gemini via `google-genai` (verificado em 03/11/2026 com google-genai 2.34.0).

    `schema` segue o formato aceito pela API do Gemini (ex.: SCHEMA_GEMINI do interpretador), que recusa
    `additionalProperties`; por isso a validação estrita continua local, com os modelos Pydantic."""

    nome = "gemini"

    def __init__(self, modelo: str | None = None, chave: str | None = None, timeout_s: float | None = None):
        self.modelo = modelo or os.environ.get("GEMINI_MODEL") or ""
        self._chave = chave or os.environ.get("GEMINI_API_KEY")
        if not self._chave or not self.modelo:
            raise RuntimeError("defina GEMINI_API_KEY e GEMINI_MODEL no .env")
        self._timeout_ms = int((timeout_s or timeout_configurado()) * 1000)
        self._api = None  # criado na primeira chamada

    def gerar_json(self, prompt: str, schema: dict | None = None) -> str:
        if self._api is None:
            from google import genai  # importação tardia: o scanner não depende do SDK
            self._api = genai.Client(api_key=self._chave, http_options={"timeout": self._timeout_ms})
        config = {"response_mime_type": "application/json"}
        if schema is not None:
            config["response_schema"] = schema
        return self._api.models.generate_content(model=self.modelo, contents=prompt, config=config).text


class VertexProvider(GeminiProvider):
    """Gemini pelo Vertex AI (Google Cloud), para usar os créditos do Google Cloud (#25).

    Autenticação por Application Default Credentials (ADC): o autor roda uma vez
    `gcloud auth application-default login`, e o Google grava as credenciais FORA do projeto. Nenhuma chave
    ou token fica no código nem no .env. Configuração: GOOGLE_CLOUD_PROJECT (obrigatório),
    GOOGLE_CLOUD_LOCATION (padrão "global") e GEMINI_MODEL. Mesmo SDK e mesmo formato de schema do Gemini."""

    nome = "vertex"

    def __init__(self, modelo: str | None = None, projeto: str | None = None, local: str | None = None,
                 timeout_s: float | None = None):
        self.modelo = modelo or os.environ.get("GEMINI_MODEL") or ""
        self._projeto = projeto or os.environ.get("GOOGLE_CLOUD_PROJECT")
        self._local = local or os.environ.get("GOOGLE_CLOUD_LOCATION") or "global"
        if not self._projeto or not self.modelo:
            raise RuntimeError("defina GOOGLE_CLOUD_PROJECT e GEMINI_MODEL no .env e autentique com "
                               "`gcloud auth application-default login`")
        self._timeout_ms = int((timeout_s or timeout_configurado()) * 1000)
        self._api = None

    def gerar_json(self, prompt: str, schema: dict | None = None) -> str:
        if self._api is None:
            from google import genai
            self._api = genai.Client(vertexai=True, project=self._projeto, location=self._local,
                                     http_options={"timeout": self._timeout_ms})
        return super().gerar_json(prompt, schema)


class DesligadoProvider:
    """IA desligada: qualquer chamada levanta IaDesligada, sem acesso à rede."""

    nome = "nenhum"
    modelo = "nenhum"

    def gerar_json(self, prompt: str, schema: dict | None = None) -> str:
        raise IaDesligada("IA desligada (LLM_PROVIDER=nenhum); nada foi enviado")


PROVEDORES: dict[str, Callable[[], LlmProvider]] = {
    "gemini": GeminiProvider,
    "vertex": VertexProvider,
    "nenhum": DesligadoProvider,
}


def nome_configurado() -> str:
    return (os.environ.get("LLM_PROVIDER") or PADRAO).strip().lower()


def ia_desligada() -> bool:
    return nome_configurado() == "nenhum"


def obter_provedor(nome: str | None = None) -> LlmProvider:
    """Cria o provedor pedido (ou o de LLM_PROVIDER). Levanta ValueError se o nome for desconhecido e
    RuntimeError se faltar configuração (ex.: chave)."""
    nome = (nome or nome_configurado()).strip().lower()
    if nome not in PROVEDORES:
        raise ValueError(f"LLM_PROVIDER desconhecido: {nome!r} (opções: {', '.join(PROVEDORES)})")
    return PROVEDORES[nome]()


def como_cliente(provedor: LlmProvider, schema: dict | None = None) -> Callable[[str], str]:
    """Adapta um provedor ao formato de cliente que o interpretador recebe (prompt -> texto JSON)."""
    return lambda prompt: provedor.gerar_json(prompt, schema)
