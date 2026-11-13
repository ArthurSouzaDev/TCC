"""Leitura dos resultados já gerados para as páginas da interface (sem Streamlit, testável).

Só lê arquivos em resultados/ e grava a avaliação humana; não executa o scanner nem a IA.
"""

import csv
import json
from pathlib import Path

from src.regras.guia import GUIA

RES = Path("resultados")
PASTA_REVISAO = RES / "2026-11-04_revisao_ia"
CRITERIOS = ["fidelidade", "correcao_tecnica", "informacoes_inventadas", "clareza"]
NIVEIS = ["atende", "parcialmente", "não atende"]
CAMPOS_HUMANOS = CRITERIOS + ["justificativa", "revisor"]
TIPO = {rid: g["tipo"] for rid, g in GUIA.items()}
DESCRICAO = {rid: g["resumo"] for rid, g in GUIA.items()}  # uma linha por regra, para a interface


# --- resultados no Benchmark ---

# Medições substituídas por uma reexecução na MESMA amostra depois de uma correção do scanner que não foi
# motivada pelo Benchmark (ver docs/decisoes.md, 12/11/2026). Ficam visíveis, mas fora dos totais.
SUBSTITUIDAS = {"2026-11-03_weakrand001_avaliacao_final": "2026-11-12_weakrand001_avaliacao_final_parser_v2"}


def _descartada(nome: str) -> bool:
    return "_v1" in nome or nome in SUBSTITUIDAS

def carregar_metricas(res: Path = RES) -> list[dict]:
    """Uma linha por execução (piloto/final) a partir dos metricas.json das pastas de avaliação."""
    linhas = []
    for pasta in sorted(res.glob("2026-11-*_*")):
        f = pasta / "metricas.json"
        if not f.exists():
            continue
        m = json.loads(f.read_text(encoding="utf-8"))
        nome = pasta.name
        if nome in ("2026-11-03_piloto", "2026-11-03_avaliacao_final"):  # formato antigo, só SQLI001
            regra, cwe = "SQLI001", 89
        else:
            regra, cwe = ", ".join(m.get("regras", ["?"])), m.get("cwe", "?")
        linhas.append({
            "regra": regra, "cwe": cwe, "tipo": TIPO.get(regra, "?"),
            "fase": "final" if "avaliacao_final" in nome else "piloto", "descartada": _descartada(nome),
            "semente": m["semente"], "casos": len(m["amostra"]),
            "TP": m["TP"], "FP": m["FP"], "TN": m["TN"], "FN": m["FN"], "avaliados": m["avaliados"],
            "cobertura": m["cobertura"], "precisao": m["precisao"], "recall": m["recall"], "f1": m["f1"],
            "taxa_fp": m["taxa_fp"], "pasta": nome,
        })
    return linhas


# --- revisão humana da IA ---

def _ler_csv(caminho: Path) -> list[dict]:
    if not caminho.exists():
        return []
    with caminho.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def chave(linha: dict) -> str:
    return f"{linha['caso']}|{linha['id_achado']}"


def carregar_avaliacoes(pasta: Path = PASTA_REVISAO) -> dict[str, dict]:
    """Avaliações humanas por caso|achado. avaliacao_humana.csv tem prioridade; valores já preenchidos
    na planilha (ex.: no Excel) são aproveitados quando o caso não foi avaliado pela interface."""
    aval = {}
    for l in _ler_csv(pasta / "planilha_revisao.csv"):
        if any(l.get(c) for c in CAMPOS_HUMANOS):
            aval[chave(l)] = {c: l.get(c, "") for c in CAMPOS_HUMANOS}
    for l in _ler_csv(pasta / "avaliacao_humana.csv"):
        aval[chave(l)] = {c: l.get(c, "") for c in CAMPOS_HUMANOS}
    return aval


def carregar_casos(pasta: Path = PASTA_REVISAO) -> list[dict]:
    """Linhas da planilha (um achado por linha), com a avaliação humana já salva em 'avaliacao'."""
    aval = carregar_avaliacoes(pasta)
    casos = []
    for l in _ler_csv(pasta / "planilha_revisao.csv"):
        l = dict(l)
        l["avaliacao"] = aval.get(chave(l), {c: "" for c in CAMPOS_HUMANOS})
        casos.append(l)
    return casos


def salvar_avaliacao(pasta: Path, caso: str, id_achado: str, valores: dict) -> None:
    """Grava/atualiza uma avaliação em avaliacao_humana.csv (arquivo separado: tools/revisao_ia.py não o apaga)."""
    caminho = pasta / "avaliacao_humana.csv"
    linhas = {chave(l): l for l in _ler_csv(caminho)}
    nova = {"caso": caso, "id_achado": id_achado, **{c: valores.get(c, "") for c in CAMPOS_HUMANOS}}
    linhas[chave(nova)] = nova
    tmp = caminho.with_suffix(".tmp")
    with tmp.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["caso", "id_achado"] + CAMPOS_HUMANOS)
        w.writeheader()
        w.writerows(sorted(linhas.values(), key=chave))
    tmp.replace(caminho)


def completa(avaliacao: dict) -> bool:
    return all(avaliacao.get(c) in NIVEIS for c in CRITERIOS)


def resumo_avaliacoes(casos: list[dict]) -> dict[str, dict[str, int]]:
    """Contagem por critério e nível, só dos achados com explicação da IA e avaliação completa."""
    feitos = [c["avaliacao"] for c in casos if c["status_ia"] == "ok" and completa(c["avaliacao"])]
    return {crit: {n: sum(1 for a in feitos if a[crit] == n) for n in NIVEIS} for crit in CRITERIOS}


def trecho_texto(texto: str, linhas: list[int], margem: int = 8) -> str:
    """Trecho numerado em volta das linhas do achado; '►' marca as linhas do achado."""
    src = texto.splitlines()
    ini = max(1, min(linhas) - margem) if linhas else 1
    fim = min(len(src), max(linhas) + margem) if linhas else len(src)
    marcadas = set(linhas)
    return "\n".join(f"{'►' if n in marcadas else ' '} {n:4d}  {src[n - 1]}" for n in range(ini, fim + 1))


def trecho_codigo(arquivo: Path, linhas: list[int], margem: int = 8) -> str | None:
    """Como trecho_texto, lendo o arquivo. None se o arquivo não existe."""
    if not arquivo.exists():
        return None
    return trecho_texto(arquivo.read_text(encoding="utf-8", errors="replace"), linhas, margem)
