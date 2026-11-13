"""Gera docs/relatorio_avaliacao.md a partir dos metricas.json em resultados/ (piloto e avaliação final por regra).

Uso: python tools/relatorio_avaliacao.py
Só lê resultados já gerados; não executa o scanner.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

RES = Path("resultados")


def fmt(v):
    return "n/d" if v is None else f"{v:.2f}"


linhas = ["# Relatório de avaliação no OWASP Benchmark (gerado por `tools/relatorio_avaliacao.py`)\n",
          "Benchmark: commit `1fa16b84f77a438a7b7c929f0e67b947b0766861`. Amostras por regra, semente fixa; a avaliação final é disjunta do piloto.",
          "Precisão, recall e F1 são calculados **só sobre os casos avaliados** (achado, ou arquivo concluído sem achado); parciais e falhas ficam fora e entram apenas na cobertura. `n/d` = indefinido (nenhum caso avaliado).\n",
          "| Regra | CWE | Fase | Semente | Casos | TP | FP | TN | FN | Avaliados | Cobertura | Precisão | Recall | F1 | Taxa FP | Pasta |",
          "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
from src.visualizacao import SUBSTITUIDAS  # noqa: E402

for pasta in sorted(RES.glob("2026-11-*_*")):
    f = pasta / "metricas.json"
    if not f.exists():
        continue
    m = json.loads(f.read_text(encoding="utf-8"))
    nome = pasta.name
    fase = "final" if "avaliacao_final" in nome else "piloto"
    if nome in ("2026-11-03_piloto", "2026-11-03_avaliacao_final"):
        regra, cwe = "SQLI001", 89
    else:
        regra = ", ".join(m.get("regras", ["?"]))
        cwe = m.get("cwe", "?")
    if "_v1" in nome:
        fase += " (v1, descartada)"
    elif nome in SUBSTITUIDAS:
        fase += f" (substituída por `{SUBSTITUIDAS[nome]}`)"
    elif "_parser_v2" in nome:
        fase += " (parser v2, 12/11)"
    linhas.append(
        f"| {regra} | {cwe} | {fase} | {m['semente']} | {len(m['amostra'])} | {m['TP']} | {m['FP']} | {m['TN']} | {m['FN']} | "
        f"{m['avaliados']} | {fmt(m['cobertura'])} | {fmt(m['precisao'])} | {fmt(m['recall'])} | {fmt(m['f1'])} | {fmt(m['taxa_fp'])} | `{nome}` |")
linhas.append("\n**Ressalvas:** ver `docs/limitacoes.md` e `docs/decisoes/fases_a_b.md` (HASH001 e CMDI001 foram ajustadas após o piloto; critérios de limitação diferem entre regras). Em 12/11/2026 o parser passou a analisar `return`, `throw`, atribuição a campo/array e a sinalizar lambdas; a reexecução de todas as amostras só mudou a avaliação final da WEAKRAND001 (3 casos seguros passaram de concluído a parcial), refeita na mesma amostra (`docs/decisoes.md`).")
Path("docs/relatorio_avaliacao.md").write_text("\n".join(linhas) + "\n", encoding="utf-8")
print("\n".join(linhas))
