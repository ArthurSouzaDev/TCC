"""Gera docs/relatorio_avaliacao.md a partir dos metricas.json em resultados/ (piloto e avaliação final por regra).

Uso: python tools/relatorio_avaliacao.py
Só lê resultados já gerados; não executa o scanner.
"""
import json
from pathlib import Path

RES = Path("resultados")


def fmt(v):
    return "n/d" if v is None else f"{v:.2f}"


linhas = ["# Relatório de avaliação no OWASP Benchmark (gerado por `tools/relatorio_avaliacao.py`)\n",
          "Benchmark: commit `1fa16b84f77a438a7b7c929f0e67b947b0766861`. Amostras por regra, semente fixa; a avaliação final é disjunta do piloto.",
          "Precisão, recall e F1 são calculados **só sobre os casos avaliados** (achado, ou arquivo concluído sem achado); parciais e falhas ficam fora e entram apenas na cobertura. `n/d` = indefinido (nenhum caso avaliado).\n",
          "| Regra | CWE | Fase | Semente | Casos | TP | FP | TN | FN | Avaliados | Cobertura | Precisão | Recall | F1 | Taxa FP | Pasta |",
          "|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|"]
for pasta in sorted(RES.glob("2026-11-03_*")):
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
    linhas.append(
        f"| {regra} | {cwe} | {fase} | {m['semente']} | {len(m['amostra'])} | {m['TP']} | {m['FP']} | {m['TN']} | {m['FN']} | "
        f"{m['avaliados']} | {fmt(m['cobertura'])} | {fmt(m['precisao'])} | {fmt(m['recall'])} | {fmt(m['f1'])} | {fmt(m['taxa_fp'])} | `{nome}` |")
linhas.append("\n**Ressalvas:** ver `docs/limitacoes.md` e `docs/decisoes/fases_a_b.md` (HASH001 e CMDI001 foram ajustadas após o piloto; critérios de limitação diferem entre regras).")
Path("docs/relatorio_avaliacao.md").write_text("\n".join(linhas) + "\n", encoding="utf-8")
print("\n".join(linhas))
