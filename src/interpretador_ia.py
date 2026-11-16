"""Interpretação do relatório por IA. A IA explica achados; nunca detecta nem altera o relatório.

O cliente é injetável (função prompt -> texto JSON), o que permite testar sem rede.
A integração real com a API fica nos provedores de `src/llm.py` (Gemini é o padrão) e usa variáveis de ambiente.
"""

from __future__ import annotations

import json
import time
from collections.abc import Callable
from pathlib import Path

from pydantic import ValidationError

from .llm import DesligadoProvider, GeminiProvider, IaDesligada, LlmProvider, como_cliente, obter_provedor
from .schemas import Explicacao, Interpretacao, RelatorioExecucao, RespostaIA

Cliente = Callable[[str], str]  # recebe o prompt, devolve o JSON bruto

INSTRUCAO = (
    "Você explica achados de um scanner estático de SQL Injection para um estudante. "
    "Use SOMENTE as informações do relatório JSON abaixo. Não invente achados, linhas ou código. "
    "Para cada achado, devolva uma explicação curta e, se couber, uma correção sugerida "
    "(consulta parametrizada). Responda em JSON no formato "
    '{"explicacoes":[{"id_achado":"F-0001","explicacao":"...","correcao_sugerida":"..."}]}. '
    "Use apenas ids de achado existentes no relatório. Arquivos 'parcial' ou sem achados "
    "NÃO significam código seguro."
)


# Schema simples para a API (o do Pydantic tem additionalProperties, que o Gemini recusa).
# A validação estrita continua sendo feita localmente com RespostaIA.
SCHEMA_GEMINI = {
    "type": "OBJECT",
    "properties": {"explicacoes": {"type": "ARRAY", "items": {
        "type": "OBJECT",
        "properties": {"id_achado": {"type": "STRING"}, "explicacao": {"type": "STRING"},
                       "correcao_sugerida": {"type": "STRING"}},
        "required": ["id_achado", "explicacao"]}}},
    "required": ["explicacoes"],
}


def montar_prompt(rel: RelatorioExecucao) -> str:
    return f"{INSTRUCAO}\n\nRELATÓRIO:\n{rel.model_dump_json(indent=2)}"


def interpretar(
    rel: RelatorioExecucao,
    cliente: Cliente,
    modelo: str = "?",
    tentativas: int = 2,
    espera_s: float = 1.0,
) -> Interpretacao:
    """Nunca levanta exceção por falha da API: devolve status 'falha' e o relatório segue válido."""
    prompt = montar_prompt(rel)
    ids = {a.id for arq in rel.arquivos for a in arq.achados}
    if not ids:
        return Interpretacao(status="ok", modelo=modelo, prompt=prompt)

    inicio = time.monotonic()
    bruta, erro, feitas = "", None, 0
    for feitas in range(1, tentativas + 1):
        try:
            bruta = cliente(prompt)
            resposta = RespostaIA.model_validate_json(bruta)
            erro = None
            break
        except (ValidationError, ValueError) as e:  # resposta fora do formato
            erro = f"resposta inválida: {e}"
        except Exception as e:  # timeout, cota, rede
            erro = f"{type(e).__name__}: {e}"
            if "429" in erro or "RESOURCE_EXHAUSTED" in erro:
                break  # cota esgotada: repetir só gasta mais cota
        if feitas < tentativas:
            time.sleep(espera_s)
    tempo = round(time.monotonic() - inicio, 3)

    base = dict(modelo=modelo, tempo_s=tempo, tentativas=feitas, prompt=prompt, saida_bruta=bruta)
    if erro is not None:
        return Interpretacao(status="falha", erro=erro, **base)

    aceitas: list[Explicacao] = []
    rejeitadas: list[str] = []
    vistos: set[str] = set()
    for ex in resposta.explicacoes:
        if ex.id_achado not in ids:
            rejeitadas.append(f"id inexistente: {ex.id_achado}")
        elif ex.id_achado in vistos:
            rejeitadas.append(f"id duplicado: {ex.id_achado}")
        else:
            vistos.add(ex.id_achado)
            aceitas.append(ex)
    faltando = ids - vistos
    status = "ok" if not rejeitadas and not faltando else "parcial"
    if faltando:
        rejeitadas.append(f"sem explicação para: {', '.join(sorted(faltando))}")
    return Interpretacao(status=status, explicacoes=aceitas, rejeitadas=rejeitadas, **base)


def registrar(interp: Interpretacao, caminho: Path) -> None:
    """Grava prompt, modelo, saída bruta, tempo e erros (resultados/)."""
    caminho.write_text(interp.model_dump_json(indent=2), encoding="utf-8")


def cliente_do_provedor(provedor: LlmProvider | None = None) -> tuple[Cliente, str]:
    """Cliente do provedor configurado em LLM_PROVIDER (padrão: Gemini). Ver src/llm.py.

    Levanta IaDesligada se LLM_PROVIDER=nenhum, ValueError para provedor desconhecido e RuntimeError se faltar
    configuração. Quem chama (interface, tools) trata a exceção; o relatório técnico continua válido."""
    provedor = provedor or obter_provedor()
    if isinstance(provedor, DesligadoProvider):
        raise IaDesligada("IA desligada (LLM_PROVIDER=nenhum); nada foi enviado")
    return como_cliente(provedor, SCHEMA_GEMINI), provedor.modelo


def cliente_gemini(timeout_s: float = 30.0) -> tuple[Cliente, str]:
    """Cliente Gemini (requer GEMINI_API_KEY e GEMINI_MODEL). Mantido por compatibilidade com
    tools/revisao_ia.py: a revisão da IA (#15) é sempre feita com o Gemini, qualquer que seja LLM_PROVIDER."""
    return cliente_do_provedor(GeminiProvider(timeout_s=timeout_s))


__all__ = ["interpretar", "registrar", "cliente_gemini", "cliente_do_provedor", "montar_prompt", "json"]
