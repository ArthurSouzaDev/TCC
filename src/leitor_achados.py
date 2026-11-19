"""Leitor do achados.csv (planilha de triagem): ler, filtrar e gravar de volta as colunas de acompanhamento.

Lê o CSV gerado por `relatorio.exportar_csv_achados`, também depois de aberto e salvo no Excel (que pode trocar a
codificação para Windows-1252). Só as colunas de acompanhamento (Situação, Responsável, Observações) são
editáveis: os dados do achado vêm do scanner e da IA e não mudam aqui. Nenhuma decisão de segurança é tomada.
"""

from __future__ import annotations

import csv
import io
from pathlib import Path

from .relatorio import COLUNAS_ACHADOS, SEP, SITUACAO_INICIAL

OBRIGATORIAS = ["ID", "Vulnerabilidade", "Arquivo", "Linha"]
EDITAVEIS = ["Situação", "Responsável", "Observações"]
SITUACOES = [SITUACAO_INICIAL, "confirmado", "falso positivo", "corrigido", "risco aceito"]


ICONES = {SITUACAO_INICIAL: "🟡", "confirmado": "🔴", "falso positivo": "⚪", "corrigido": "🟢",
          "risco aceito": "🔵"}
AJUDA_SITUACAO = {
    SITUACAO_INICIAL: "ainda não revisado",
    "confirmado": "o problema existe e precisa ser corrigido",
    "falso positivo": "o scanner errou: não há problema",
    "corrigido": "o código já foi ajustado",
    "risco aceito": "existe, mas a equipe decidiu não corrigir agora",
}


class CsvInvalido(ValueError):
    pass


def selo(situacao: str) -> str:
    """Situação com o ícone de cor, para listas e tabelas."""
    return f"{ICONES.get(situacao, '⚫')} {situacao or 'sem situação'}"


def triado(linha: dict) -> bool:
    """Já passou pela triagem: tem uma situação diferente de 'a verificar'."""
    return linha.get("Situação", "") not in ("", SITUACAO_INICIAL)


def data_legivel(iniciado_em: str) -> str:
    """'2026-11-18T13:25:04-03:00' -> '18/11/2026 às 13:25'; devolve o texto original se não reconhecer."""
    try:
        data, hora = iniciado_em.split("T")
        a, m, d = data.split("-")
        return f"{d}/{m}/{a} às {hora[:5]}"
    except ValueError:
        return iniciado_em


def _texto(dados: bytes) -> str:
    try:
        return dados.decode("utf-8-sig")
    except UnicodeDecodeError:  # salvo pelo Excel em português ("CSV (separado por vírgulas)")
        return dados.decode("cp1252")


def ler(dados: bytes) -> list[dict]:
    """Bytes de um achados.csv -> uma linha (dict coluna -> texto) por achado.

    Aceita separador ';' (padrão do projeto) ou ','. Colunas de acompanhamento ausentes são criadas vazias.
    Levanta CsvInvalido se faltar alguma coluna obrigatória ou se houver ID repetido."""
    texto = _texto(dados)
    primeira = texto.split("\n", 1)[0]
    sep = SEP if primeira.count(SEP) >= primeira.count(",") else ","
    leitor = csv.DictReader(io.StringIO(texto, newline=""), delimiter=sep)
    faltando = [c for c in OBRIGATORIAS if c not in (leitor.fieldnames or [])]
    if faltando:
        raise CsvInvalido(f"não parece um achados.csv deste scanner (faltam as colunas {', '.join(faltando)})")
    linhas = []
    for l in leitor:
        l = {k: (v or "") for k, v in l.items() if k is not None}
        for c in EDITAVEIS:
            l.setdefault(c, "")
        linhas.append(l)
    ids = [l["ID"] for l in linhas]
    if len(ids) != len(set(ids)):
        raise CsvInvalido("IDs repetidos: o arquivo mistura achados de execuções diferentes")
    return linhas


def colunas(linhas: list[dict]) -> list[str]:
    """Colunas na ordem do projeto; colunas extras (acrescentadas no Excel) vão para o fim, preservadas."""
    presentes = list(dict.fromkeys(c for l in linhas for c in l)) or COLUNAS_ACHADOS
    return [c for c in COLUNAS_ACHADOS if c in presentes] + [c for c in presentes if c not in COLUNAS_ACHADOS]


def aplicar_edicoes(linhas: list[dict], edicoes: dict[str, dict]) -> list[dict]:
    """Nova lista com as colunas editáveis trocadas por ID (`edicoes`: ID -> {coluna: valor}). Outras colunas
    e IDs desconhecidos são ignorados."""
    return [l | {c: str(v) for c, v in edicoes.get(l["ID"], {}).items() if c in EDITAVEIS} for l in linhas]


def filtrar(linhas: list[dict], vulnerabilidades=(), arquivos=(), situacoes=(), busca: str = "") -> list[dict]:
    """Filtros vazios não restringem. A busca procura o texto (sem diferenciar maiúsculas) em todas as colunas."""
    busca = busca.strip().lower()
    return [l for l in linhas
            if (not vulnerabilidades or l["Vulnerabilidade"] in vulnerabilidades)
            and (not arquivos or l["Arquivo"] in arquivos)
            and (not situacoes or l.get("Situação", "") in situacoes)
            and (not busca or any(busca in str(v).lower() for v in l.values()))]


def para_bytes(linhas: list[dict]) -> bytes:
    """CSV no formato do projeto (';' e UTF-8 com BOM, para o Excel em português)."""
    saida = io.StringIO(newline="")
    w = csv.DictWriter(saida, fieldnames=colunas(linhas), delimiter=SEP, extrasaction="ignore")
    w.writeheader()
    w.writerows(linhas)
    return saida.getvalue().encode("utf-8-sig")


def gravar(linhas: list[dict], caminho: Path) -> None:
    caminho.write_bytes(para_bytes(linhas))
