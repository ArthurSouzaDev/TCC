"""Classifica por que os casos do Benchmark ficaram parciais. Só lê relatório e gabarito; não altera regras.

Uso: python tools/analise_erros.py resultados/<execucao> [--cwe 89] [--benchmark pasta]
"""
import collections
import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from src.avaliador import carregar_gabarito  # noqa: E402

import argparse  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("pasta", type=Path, help="pasta com relatorio.json (saída de piloto_benchmark.py)")
ap.add_argument("--cwe", type=int, default=89)
ap.add_argument("--benchmark", type=Path, default=Path("dados/benchmark/BenchmarkJava"))
args = ap.parse_args()
pasta = args.pasta
if not (pasta / "relatorio.json").exists():
    sys.exit(f"relatorio.json não encontrado em {pasta}")
rel = json.loads((pasta / "relatorio.json").read_text(encoding="utf-8"))
gab = carregar_gabarito(args.benchmark / "expectedresults-1.2.csv", args.cwe)


def categoria(motivo: str) -> str:
    """Resume o motivo de uma limitação (genérico para todas as regras)."""
    m = re.match(r"construção '([^']+)'", motivo)
    if m:
        return f"construção não analisada: {m.group(1)}"
    m = re.match(r"(.+?) em (.+?) não pôde ser determinad[oa]", motivo, re.S)
    if m:
        o = m.group(2).split("(")[0].strip()
        destino = ("new " + o.split(".")[-1]) if o.startswith("new ") else o.split(".")[-1]
        return f"{m.group(1)} indeterminado(a) em: {destino}"
    return re.sub(r"\s+", " ", motivo)[:70]


por_categoria = collections.Counter()   # categorias distintas por arquivo
por_estado = collections.Counter()
primeira = collections.Counter()        # categoria "principal" (a primeira limitação) por arquivo
for a in rel["arquivos"]:
    caso = Path(a["arquivo"]).stem
    por_estado[(a["estado"], "vulnerável" if gab[caso] else "seguro")] += 1
    cats = list(dict.fromkeys(categoria(l["motivo"]) for l in a["limitacoes"]))
    for c in cats:
        por_categoria[c] += 1
    if cats:
        primeira[cats[0]] += 1

linhas = ["# Análise dos casos parciais\n", f"Execução: `{pasta.as_posix()}` ({len(rel['arquivos'])} arquivos)\n",
          "## Estado por classe real\n", "| estado | classe | n |", "|---|---|---|"]
linhas += [f"| {e} | {c} | {n} |" for (e, c), n in sorted(por_estado.items())]
linhas += ["\n## Arquivos afetados por cada limitação (um arquivo pode ter várias)\n", "| limitação | arquivos |", "|---|---|"]
linhas += [f"| {c} | {n} |" for c, n in por_categoria.most_common()]
linhas += ["\n## Primeira limitação de cada arquivo\n", "| limitação | arquivos |", "|---|---|"]
linhas += [f"| {c} | {n} |" for c, n in primeira.most_common()]
(pasta / "analise_erros.md").write_text("\n".join(linhas) + "\n", encoding="utf-8")
print("\n".join(linhas))
