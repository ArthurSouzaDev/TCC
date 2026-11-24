"""Interpretação do relatório por IA. A IA explica achados e sugere correções; nunca detecta nem altera o relatório.

O cliente é injetável (função prompt -> texto JSON), o que permite testar sem rede.
A integração real com a API fica nos provedores de `src/llm.py` (Gemini é o padrão) e usa variáveis de ambiente.

Duas versões de prompt (gravada em `Interpretacao.versao_prompt`):
- v1: o prompt original, escrito para SQL Injection; recebe o relatório JSON e devolve só texto. Mantido sem
  nenhuma mudança porque as explicações da revisão humana (#15) foram geradas com ele.
- v2 (padrão desde 16/11/2026, #46, pedido do orientador): vale para as 11 regras; recebe cada achado com o
  trecho do código e a orientação de correção da regra (`guia.py`) e devolve também o **código corrigido**.
"""

from __future__ import annotations

import json
import os
import re
import time
from collections.abc import Callable
from pathlib import Path

from pydantic import ValidationError

from .correcao import trecho_numerado
from .llm import DesligadoProvider, GeminiProvider, IaDesligada, LlmProvider, como_cliente, obter_provedor
from .schemas import Explicacao, Interpretacao, RelatorioExecucao, RespostaIA

Cliente = Callable[[str], str]  # recebe o prompt, devolve o JSON bruto
VERSOES_PROMPT = ("v1", "v2", "v3")
MARGEM_TRECHO = 5
# 503 UNAVAILABLE ("high demand"): sobrecarga temporária do Google, sem relação com o pedido. Em 18/11/2026 até um
# pedido mínimo recebeu 503/504 em vários modelos. Vale esperar e repetir: uma espera por nova tentativa.
ESPERAS_SOBRECARGA_S = (10.0, 30.0)
_SOBRECARGA = ("503", "UNAVAILABLE")
_NAO_REPETIR = ("429", "RESOURCE_EXHAUSTED", "504", "DEADLINE_EXCEEDED")  # linhas de contexto antes e depois do achado enviadas à IA (v2)

# --- v1: NÃO alterar (as explicações da revisão humana, #15, dependem dele) ---
INSTRUCAO = (
    "Você explica achados de um scanner estático de SQL Injection para um estudante. "
    "Use SOMENTE as informações do relatório JSON abaixo. Não invente achados, linhas ou código. "
    "Para cada achado, devolva uma explicação curta e, se couber, uma correção sugerida "
    "(consulta parametrizada). Responda em JSON no formato "
    '{"explicacoes":[{"id_achado":"F-0001","explicacao":"...","correcao_sugerida":"..."}]}. '
    "Use apenas ids de achado existentes no relatório. Arquivos 'parcial' ou sem achados "
    "NÃO significam código seguro."
)

# --- v2 ---
INSTRUCAO_V2 = (
    "Você ajuda um estudante a CORRIGIR vulnerabilidades em código Java encontradas por um scanner estático. "
    "O objetivo é defensivo: explicar o problema e propor o código corrigido.\n"
    "Regras:\n"
    "1. Use SOMENTE os achados e trechos abaixo. Não invente achados, linhas, classes ou métodos que não aparecem.\n"
    "2. Para cada achado, devolva:\n"
    "   - explicacao: 2 a 4 frases, em português, dizendo o que o código faz de errado NESTE trecho, por que é "
    "perigoso e como a correção resolve;\n"
    "   - correcao_sugerida: uma frase resumindo a correção;\n"
    "   - codigo_corrigido: o código Java que SUBSTITUI as linhas linha_inicio a linha_fim do trecho (inclusive), "
    "sem os números de linha, com a mesma indentação; mude o mínimo necessário, mantenha nomes e estilo e siga a "
    "orientação de correção do achado;\n"
    "   - linha_inicio e linha_fim: o intervalo substituído, que precisa estar DENTRO do trecho mostrado.\n"
    "3. Se a correção exigir mudar algo fora do trecho (ex.: outra classe, configuração), não devolva "
    "codigo_corrigido: explique em correcao_sugerida o que precisa mudar.\n"
    "4. Nunca escreva exploits, payloads de ataque ou exemplos de entrada maliciosa.\n"
    "5. Arquivos 'parcial' ou sem achados NÃO significam código seguro; não afirme que o restante está seguro.\n"
    "Responda só em JSON no formato "
    '{"explicacoes":[{"id_achado":"F-0001","explicacao":"...","correcao_sugerida":"...",'
    '"codigo_corrigido":"...","linha_inicio":8,"linha_fim":9}]}, com um item por achado e apenas os ids listados.'
)


# --- v3 (19/11/2026, auditoria das correções: prompt-correcao-vulnerabilidades.md) ---
# O v2 continua aqui sem mudança, para os resultados gravados com ele (piloto de 16/11) serem reproduzíveis.
INSTRUCAO_V3 = INSTRUCAO_V2.replace(
    "4. Nunca escreva exploits",
    "4. O codigo_corrigido precisa COMPILAR no Java 17 e rodar sem erro:\n"
    "   a) use só a API padrão do Java (java.*, javax.*) e o que já existe no trecho; NÃO use bibliotecas "
    "externas (ex.: OWASP Java Encoder, Apache Commons) nem classes que não existem (ex.: um VariableResolver "
    "inventado). Se precisar de uma classe auxiliar, escreva-a dentro do próprio código (classe anônima ou lambda);\n"
    "   b) em imports, liste o nome completo de cada classe fora de java.lang que o código novo usa "
    "(ex.: \"java.security.SecureRandom\"); as que o arquivo já importa são ignoradas. Lista vazia se nenhuma;\n"
    "   c) valores de request.getParameter(...) e de qualquer entrada podem ser null: verifique null (e vazio, "
    "quando fizer sentido) ANTES de chamar qualquer método neles e rejeite o valor inválido (exceção ou retorno "
    "seguro);\n"
    "   d) validações falham fechadas: o que não passar na verificação é recusado;\n"
    "   e) não repita chamadas com efeito colateral (ex.: cipher.doFinal, leitura de stream): chame uma vez e "
    "guarde o resultado numa variável;\n"
    "   f) siga a diretriz_de_correcao do achado, quando houver.\n"
    "5. Nunca escreva exploits",
).replace("5. Arquivos 'parcial'", "6. Arquivos 'parcial'").replace(
    '"codigo_corrigido":"...","linha_inicio":8,"linha_fim":9}',
    '"codigo_corrigido":"...","linha_inicio":8,"linha_fim":9,"imports":["java.security.SecureRandom"]}')
assert INSTRUCAO_V3 != INSTRUCAO_V2 and "6. Arquivos" in INSTRUCAO_V3 and '"imports"' in INSTRUCAO_V3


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

# O prompt v2 NÃO envia schema à API, só pede JSON (response_mime_type). Em 16/11/2026, com um schema que
# incluía codigo_corrigido, o gemini-3.5-flash travou até o prazo (504 DEADLINE_EXCEEDED, também com 180 s);
# o mesmo prompt sem schema respondeu normalmente. O formato continua garantido pela validação local (RespostaIA).


def _trechos(rel: RelatorioExecucao, codigos: dict[str, str] | None) -> dict[str, tuple[int, int, str]]:
    """id do achado -> (primeira linha, última linha, trecho numerado) enviado à IA."""
    from .relatorio import _linhas_fonte  # import local: relatorio não depende do interpretador

    saida = {}
    for arq in rel.arquivos:
        codigo = "\n".join(_linhas_fonte(arq.arquivo, codigos))
        for x in arq.achados:
            saida[x.id] = trecho_numerado(codigo, x.linhas, MARGEM_TRECHO)
    return saida


def _prompt_v2(rel: RelatorioExecucao, trechos: dict[str, tuple[int, int, str]], versao: str = "v2") -> str:
    """Prompt com achados e trechos. v3 = instrução do v3 e a diretriz de correção de cada regra."""
    from .regras import REGRAS
    from .regras.guia import GUIA

    blocos = []
    for arq in rel.arquivos:
        for x in arq.achados:
            g = GUIA.get(x.regra, {})
            ini, fim, trecho = trechos[x.id]
            dados = {
                "id_achado": x.id, "arquivo": arq.arquivo, "estado_do_arquivo": arq.estado,
                "regra": x.regra, "vulnerabilidade": REGRAS[x.regra].nome if x.regra in REGRAS else x.regra,
                "cwe": f"CWE-{x.cwe}", "categoria_owasp": g.get("owasp", ""), "metodo": x.metodo,
                "linhas": x.linhas, "fonte": x.fonte, "destino": x.destino, "percurso": x.percurso,
                "motivo_do_scanner": x.motivo, "orientacao_de_correcao": g.get("como_corrigir", ""),
                "referencia": g.get("referencia", ""),
            }
            if versao == "v3" and g.get("diretriz_ia"):
                dados["diretriz_de_correcao"] = g["diretriz_ia"]
            cabecalho = f"TRECHO (linhas {ini} a {fim}):" if trecho else "TRECHO: (código indisponível)"
            blocos.append(f"ACHADO {x.id}\n{json.dumps(dados, ensure_ascii=False, indent=2)}\n"
                          f"{cabecalho}\n{trecho}")
    instrucao = INSTRUCAO_V3 if versao == "v3" else INSTRUCAO_V2
    return f"{instrucao}\n\n" + "\n\n".join(blocos)


def montar_prompt(rel: RelatorioExecucao, versao: str = "v1", codigos: dict[str, str] | None = None) -> str:
    """v1 (padrão desta função, por compatibilidade): idêntico ao original. v2: achados + trechos de código."""
    if versao == "v1":
        # sem os campos de exportação (#55): o texto do v1 fica idêntico ao usado na revisão (#15)
        corpo = rel.model_dump_json(indent=2, exclude={"interpretacao_ia", "codigos_fonte", "plano_de_correcao"})
        return f"{INSTRUCAO}\n\nRELATÓRIO:\n{corpo}"
    if versao in ("v2", "v3"):
        return _prompt_v2(rel, _trechos(rel, codigos), versao)
    raise ValueError(f"versão de prompt desconhecida: {versao!r} (opções: {', '.join(VERSOES_PROMPT)})")


def _validar_codigo(ex: Explicacao, limites: tuple[int, int, str] | None) -> str | None:
    """Motivo para descartar o código corrigido, ou None se ele é aceitável (intervalo dentro do trecho enviado)."""
    if ex.linha_inicio is None or ex.linha_fim is None:
        return "sem linha_inicio/linha_fim"
    if limites is None or not limites[2]:
        return "código do arquivo indisponível"
    ini, fim, _ = limites
    if not (ini <= ex.linha_inicio <= ex.linha_fim <= fim):
        return f"linhas {ex.linha_inicio}-{ex.linha_fim} fora do trecho enviado ({ini}-{fim})"
    return None


def _chamar(cliente: Cliente, prompt: str, tentativas: int, espera_s: float,
            esperas_sobrecarga: tuple[float, ...]) -> tuple[str, RespostaIA | None, str | None, int]:
    """Chama um modelo com as regras de nova tentativa. Devolve (saída bruta, resposta válida, erro, chamadas)."""
    bruta, erro, feitas, comuns, sobrecargas, resposta = "", None, 0, 0, 0, None
    while True:
        feitas += 1
        try:
            bruta = cliente(prompt)
            resposta = RespostaIA.model_validate_json(bruta)
            erro = None
            break
        except (ValidationError, ValueError) as e:  # resposta fora do formato
            erro = f"resposta inválida: {e}"
        except Exception as e:  # timeout, cota, rede
            erro = f"{type(e).__name__}: {e}"
            if any(c in erro for c in _NAO_REPETIR):
                break  # cota esgotada ou prazo estourado: repetir só gasta cota e multiplica a espera
            if any(c in erro for c in _SOBRECARGA):
                if sobrecargas >= len(esperas_sobrecarga):
                    break
                time.sleep(esperas_sobrecarga[sobrecargas])
                sobrecargas += 1
                continue
        comuns += 1
        if comuns >= tentativas:
            break
        time.sleep(espera_s)
    return bruta, resposta, erro, feitas


_IMPORT = re.compile(r"(static\s+)?[A-Za-z_]\w*(\.[A-Za-z_]\w*)+(\.\*)?")
# pacotes da plataforma (JDK, Jakarta/Java EE, DOM/SAX): o resto é biblioteca que o projeto precisa declarar
_PLATAFORMA = ("java.", "javax.", "jakarta.", "org.w3c.dom.", "org.xml.sax.")
# nome qualificado de classe usado direto no código (ex.: org.owasp.encoder.Encode.forHtml)
_QUALIFICADO = re.compile(r"\b((?:[a-z_]\w*\.){2,}[A-Z]\w*)")


def _normalizar_imports(imports: list[str]) -> tuple[list[str], list[str]]:
    """"import java.util.List;" -> "java.util.List". Devolve (válidos sem repetição, inválidos)."""
    validos, invalidos = [], []
    for bruto in imports:
        i = bruto.strip().removeprefix("import").strip().rstrip(";").strip()
        (validos if _IMPORT.fullmatch(i) else invalidos).append(i if _IMPORT.fullmatch(i) else bruto)
    return list(dict.fromkeys(validos)), invalidos


def _avisos_codigo(ex: Explicacao) -> list[str]:
    """Sinais de que o código sugerido pode não compilar no projeto: dependência fora da plataforma Java."""
    externos = [i.removeprefix("static ").strip() for i in ex.imports
                if not i.removeprefix("static ").strip().startswith(_PLATAFORMA)]
    externos += [q for q in _QUALIFICADO.findall(ex.codigo_corrigido or "") if not q.startswith(_PLATAFORMA)]
    externos = list(dict.fromkeys(externos))
    return [f"o código sugerido usa {', '.join(externos)}, fora da biblioteca padrão do Java: confirme que a "
            "dependência existe no projeto (pom.xml) antes de usar"] if externos else []


def interpretar(
    rel: RelatorioExecucao,
    cliente: Cliente,
    modelo: str = "?",
    tentativas: int = 2,
    espera_s: float = 1.0,
    esperas_sobrecarga: tuple[float, ...] = ESPERAS_SOBRECARGA_S,
    versao_prompt: str = "v3",
    codigos: dict[str, str] | None = None,
    reserva: tuple[Cliente, str] | None = None,
) -> Interpretacao:
    """Nunca levanta exceção por falha da API: devolve status 'falha' e o relatório segue válido.

    `codigos` (arquivo -> texto) é usado no v2 quando o arquivo não está mais no disco (ex.: interface).
    `tentativas` vale para erros comuns; um 503 (servidor sobrecarregado) ganha uma tentativa extra para cada
    espera de `esperas_sobrecarga`. 429 e 504 não são repetidos.

    `reserva` = (cliente, modelo) do modelo secundário (GEMINI_MODEL_RESERVA). Se o principal falhar por qualquer
    motivo, o mesmo prompt vai para a reserva; com reserva, o principal não espera em 503 (a reserva é a
    alternativa mais rápida). `modelo` da interpretação passa a ser o que respondeu, e o erro do principal fica
    em `falha_modelo_principal`."""
    com_codigo = versao_prompt in ("v2", "v3")
    trechos = _trechos(rel, codigos) if com_codigo else {}
    prompt = _prompt_v2(rel, trechos, versao_prompt) if com_codigo else montar_prompt(rel, versao_prompt)
    ids = {a.id for arq in rel.arquivos for a in arq.achados}
    if not ids:
        return Interpretacao(status="ok", modelo=modelo, prompt=prompt, versao_prompt=versao_prompt)

    inicio = time.monotonic()
    bruta, resposta, erro, feitas = _chamar(cliente, prompt, tentativas, espera_s,
                                            esperas_sobrecarga if reserva is None else ())
    falha_principal = None
    if erro is not None and reserva is not None:
        falha_principal = f"{modelo}: {erro}"
        cliente, modelo = reserva
        bruta, resposta, erro, mais = _chamar(cliente, prompt, tentativas, espera_s, esperas_sobrecarga)
        feitas += mais
    tempo = round(time.monotonic() - inicio, 3)

    base = dict(modelo=modelo, tempo_s=tempo, tentativas=feitas, prompt=prompt, saida_bruta=bruta,
                versao_prompt=versao_prompt, falha_modelo_principal=falha_principal)
    if erro is not None:
        return Interpretacao(status="falha", erro=erro, **base)

    aceitas: list[Explicacao] = []
    rejeitadas: list[str] = []
    avisos: list[str] = []
    vistos: set[str] = set()
    for ex in resposta.explicacoes:
        if ex.id_achado not in ids:
            rejeitadas.append(f"id inexistente: {ex.id_achado}")
            continue
        if ex.id_achado in vistos:
            rejeitadas.append(f"id duplicado: {ex.id_achado}")
            continue
        vistos.add(ex.id_achado)
        if ex.codigo_corrigido is not None and not ex.codigo_corrigido.strip():
            ex = ex.model_copy(update={"codigo_corrigido": None})
        if ex.codigo_corrigido is not None:
            motivo = _validar_codigo(ex, trechos.get(ex.id_achado)) if com_codigo else "prompt v1"
            if motivo:  # a explicação fica; só o código é descartado
                rejeitadas.append(f"código corrigido de {ex.id_achado} descartado: {motivo}")
                ex = ex.model_copy(update={"codigo_corrigido": None, "linha_inicio": None, "linha_fim": None,
                                           "imports": []})
        if ex.codigo_corrigido is None and ex.imports:
            ex = ex.model_copy(update={"imports": []})  # sem código, imports não têm onde ir
        if ex.imports:
            validos, invalidos = _normalizar_imports(ex.imports)
            rejeitadas.extend(f"import inválido em {ex.id_achado} descartado: {i!r}" for i in invalidos)
            ex = ex.model_copy(update={"imports": validos})
        if ex.codigo_corrigido:
            avisos.extend(f"{ex.id_achado}: {a}" for a in _avisos_codigo(ex))
        aceitas.append(ex)
    faltando = ids - vistos
    status = "ok" if not rejeitadas and not faltando else "parcial"
    if faltando:
        rejeitadas.append(f"sem explicação para: {', '.join(sorted(faltando))}")
    return Interpretacao(status=status, explicacoes=aceitas, rejeitadas=rejeitadas, avisos=avisos, **base)


def mensagem_para_pessoa(erro: str | None) -> str:
    """Erro técnico da API -> frase curta para a interface (o erro completo continua na Interpretacao)."""
    erro = erro or ""
    if any(c in erro for c in _SOBRECARGA):
        return ("O Gemini está sobrecarregado no momento (503, alta demanda no Google). Não é problema do código "
                "nem do tamanho do arquivo; tente de novo em alguns minutos.")
    if "504" in erro or "DEADLINE_EXCEEDED" in erro:
        return ("O Gemini não respondeu dentro do prazo (504). Costuma ser sobrecarga do Google; tente de novo em "
                "alguns minutos ou aumente LLM_TIMEOUT_S no .env.")
    if "429" in erro or "RESOURCE_EXHAUSTED" in erro:
        return "Cota da API esgotada (429): limite por minuto ou por dia. Aguarde e tente de novo."
    return f"IA indisponível: {erro}"


def registrar(interp: Interpretacao, caminho: Path) -> None:
    """Grava prompt, modelo, saída bruta, tempo e erros (resultados/)."""
    caminho.write_text(interp.model_dump_json(indent=2), encoding="utf-8")


def cliente_do_provedor(provedor: LlmProvider | None = None, schema: dict | None = None) -> tuple[Cliente, str]:
    """Cliente do provedor configurado em LLM_PROVIDER (padrão: Gemini). Ver src/llm.py.

    `schema=None` (padrão, prompt v2): a API recebe só o pedido de JSON, sem schema (ver nota acima).
    Levanta IaDesligada se LLM_PROVIDER=nenhum, ValueError para provedor desconhecido e RuntimeError se faltar
    configuração. Quem chama (interface, tools) trata a exceção; o relatório técnico continua válido."""
    provedor = provedor or obter_provedor()
    if isinstance(provedor, DesligadoProvider):
        raise IaDesligada("IA desligada (LLM_PROVIDER=nenhum); nada foi enviado")
    return como_cliente(provedor, schema), provedor.modelo


def cliente_reserva(provedor: LlmProvider | None = None, schema: dict | None = None) -> tuple[Cliente, str] | None:
    """(cliente, modelo) do modelo secundário (GEMINI_MODEL_RESERVA), no mesmo provedor do principal; None se não
    estiver configurado, se for igual ao principal ou se a IA estiver desligada."""
    reserva = (os.environ.get("GEMINI_MODEL_RESERVA") or "").strip()
    provedor = provedor or obter_provedor()
    if not reserva or isinstance(provedor, DesligadoProvider) or reserva == provedor.modelo:
        return None
    try:
        segundo = type(provedor)(modelo=reserva)
    except TypeError:  # provedor que não aceita escolher o modelo: sem reserva
        return None
    return como_cliente(segundo, schema), reserva


def cliente_gemini(timeout_s: float | None = None) -> tuple[Cliente, str]:
    """Cliente Gemini com o schema do prompt v1 (requer GEMINI_API_KEY e GEMINI_MODEL). Mantido para
    tools/revisao_ia.py: a revisão da IA (#15) usa sempre o Gemini e o prompt v1, qualquer que seja LLM_PROVIDER."""
    return cliente_do_provedor(GeminiProvider(timeout_s=timeout_s), SCHEMA_GEMINI)


__all__ = ["interpretar", "mensagem_para_pessoa", "registrar", "cliente_gemini", "cliente_do_provedor", "cliente_reserva", "montar_prompt", "json"]
