"""Piloto no Benchmark: sorteia casos de uma CWE (semente fixa), roda o scanner e mede com o avaliador.

Uso: python tools/piloto_benchmark.py --cwe 89 --regras SQLI001 [--n 10] [--semente 42] [--excluir metricas.json] [--benchmark pasta] --saida resultados/...
Só mede; não altera nenhuma regra.
"""
import argparse
import json
import random
import shutil
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from src.avaliador import avaliar, carregar_gabarito  # noqa: E402
from src.relatorio import exportar_csv, exportar_json  # noqa: E402
from src.scanner import analisar_pasta  # noqa: E402

p = argparse.ArgumentParser()
p.add_argument("--cwe", type=int, default=89)
p.add_argument("--regras", nargs="+", required=True, help="ids das regras avaliadas (só elas rodam)")
p.add_argument("--benchmark", type=Path, default=Path("dados/benchmark/BenchmarkJava"))
p.add_argument("--n", type=int, default=10, help="casos por classe (vulnerável / seguro)")
p.add_argument("--semente", type=int, default=42)
p.add_argument("--excluir", type=Path, help="metricas.json cuja amostra deve ser excluida (disjunta)")
p.add_argument("--saida", type=Path, required=True)
a = p.parse_args()

BM = a.benchmark
gab = carregar_gabarito(BM / "expectedresults-1.2.csv", a.cwe)
rng = random.Random(a.semente)
excluidos = set(json.loads(a.excluir.read_text(encoding="utf-8"))["amostra"]) if a.excluir else set()
gab_total = gab
gab = {k: v for k, v in gab.items() if k not in excluidos}
vuln = rng.sample(sorted(k for k, v in gab.items() if v), a.n)
segu = rng.sample(sorted(k for k, v in gab.items() if not v), a.n)
amostra = sorted(vuln + segu)
gab_amostra = {k: gab[k] for k in amostra}

stage = Path(f"resultados/tmp/amostra_cwe{a.cwe}")  # fora do Git; caminhos relativos no relatório
shutil.rmtree(stage, ignore_errors=True)
stage.mkdir(parents=True)
for k in amostra:
    shutil.copy(BM / "src/main/java/org/owasp/benchmark/testcode" / f"{k}.java", stage)
rel = analisar_pasta(stage, a.regras)
a.saida.mkdir(parents=True, exist_ok=True)
exportar_json(rel, a.saida / "relatorio.json")
exportar_csv(rel, a.saida / "relatorio.csv")
m = avaliar(rel, gab_amostra)
(a.saida / "metricas.json").write_text(json.dumps({
    "cwe": a.cwe, "regras": a.regras, "benchmark_total": len(gab_total), "excluidos": len(excluidos), "semente": a.semente, "amostra": amostra, **m.como_dict()}, indent=2), encoding="utf-8")
print(json.dumps(m.como_dict(), indent=2))
print(rel.cobertura)
