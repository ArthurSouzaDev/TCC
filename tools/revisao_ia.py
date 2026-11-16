"""Prepara a revisão humana das explicações da IA.

Sorteia achados de relatórios já gerados (avaliação final), pede a explicação à IA e grava uma planilha CSV
com as colunas de avaliação EM BRANCO para o revisor humano preencher.
Os casos NÃO são os usados para validar o prompt (só exemplos_dev/01_concatenado foi usado).

Uso: python tools/revisao_ia.py --saida resultados/2026-11-04_revisao_ia [--por-regra 5] [--semente 42]
"""
import argparse
import csv
import json
import random
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from src.config import carregar_env  # noqa: E402
from src.interpretador_ia import cliente_gemini, interpretar, registrar  # noqa: E402
from src.schemas import Cobertura, Interpretacao, RelatorioArquivo, RelatorioExecucao  # noqa: E402

FONTES = {  # regra -> pasta de avaliação final com achados
    "HASH001": "2026-11-03_hash001_avaliacao_final",
    "WEAKRAND001": "2026-11-03_weakrand001_avaliacao_final",
    "CRYPTO001": "2026-11-03_crypto001_avaliacao_final",
    "COOKIE001": "2026-11-03_cookie001_avaliacao_final",
}

ap = argparse.ArgumentParser()
ap.add_argument("--saida", type=Path, required=True)
ap.add_argument("--por-regra", type=int, default=5)
ap.add_argument("--semente", type=int, default=42)
ap.add_argument("--benchmark", type=Path, default=Path("dados/benchmark/BenchmarkJava"))
a = ap.parse_args()
carregar_env()
rng = random.Random(a.semente)

casos = []
for regra, pasta in FONTES.items():
    rel = json.loads(Path("resultados", pasta, "relatorio.json").read_text(encoding="utf-8"))
    com_achado = sorted((x for x in rel["arquivos"] if x["achados"]), key=lambda x: x["arquivo"])
    for arq in rng.sample(com_achado, min(a.por_regra, len(com_achado))):
        casos.append((regra, rel, arq))

(a.saida / "relatorios").mkdir(parents=True, exist_ok=True)
(a.saida / "interpretacoes").mkdir(parents=True, exist_ok=True)
cliente, modelo = cliente_gemini()

LINHAS = re.compile(r"\blinhas?\s+(\d+)", re.I)
campos = ["caso", "regra", "id_achado", "linhas", "evidencia", "motivo_scanner", "arquivo_para_conferir",
          "status_ia", "explicacao_ia", "correcao_sugerida_ia", "verif_auto_ids_validos", "verif_auto_linhas_citadas_existem",
          "fidelidade", "correcao_tecnica", "informacoes_inventadas", "clareza", "justificativa", "revisor"]
linhas_csv = []
for i, (regra, rel, arq) in enumerate(casos, 1):
    caso = Path(arq["arquivo"]).stem
    arq = dict(arq)
    arq["achados"] = [{**x, "id": f"F-{j:04d}"} for j, x in enumerate(arq["achados"], 1)]
    exec_ = RelatorioExecucao(
        execucao_id=rel["execucao_id"], iniciado_em=rel["iniciado_em"], versao_scanner=rel["versao_scanner"],
        versoes_regras=rel["versoes_regras"], entrada=arq["arquivo"], arquivos=[RelatorioArquivo(**arq)],
        cobertura=Cobertura(total=1, **{arq["estado"]: 1}),
    )
    (a.saida / "relatorios" / f"{i:02d}_{caso}.json").write_text(exec_.model_dump_json(indent=2), encoding="utf-8")
    arq_interp = a.saida / "interpretacoes" / f"{i:02d}_{caso}.json"
    interp = None
    if arq_interp.exists():  # retomável: reaproveita o que já deu certo (poupa cota)
        antiga = Interpretacao.model_validate_json(arq_interp.read_text(encoding="utf-8"))
        if antiga.status != "falha":
            interp = antiga
    if interp is None:
        # prompt v1 fixo: as 15 explicações já geradas e a revisão humana (#15) usam essa versão
        interp = interpretar(exec_, cliente, modelo, tentativas=3, espera_s=5, versao_prompt="v1")
        registrar(interp, arq_interp)
    print(f"{i:02d} {regra} {caso}: {interp.status} ({interp.tempo_s}s)")
    por_id = {e.id_achado: e for e in interp.explicacoes}
    for ach in exec_.arquivos[0].achados:
        ex = por_id.get(ach.id)
        citadas = {int(n) for n in LINHAS.findall(ex.explicacao)} if ex else set()
        linhas_csv.append({
            "caso": caso, "regra": regra, "id_achado": ach.id, "linhas": " ".join(map(str, ach.linhas)),
            "evidencia": ach.evidencia, "motivo_scanner": ach.motivo,
            "arquivo_para_conferir": f"{a.benchmark.as_posix()}/src/main/java/org/owasp/benchmark/testcode/{caso}.java",
            "status_ia": interp.status, "explicacao_ia": ex.explicacao if ex else "", "correcao_sugerida_ia": (ex.correcao_sugerida or "") if ex else "",
            "verif_auto_ids_validos": "sim" if ex else "sem explicação",
            "verif_auto_linhas_citadas_existem": ("n/a" if not citadas else "sim" if citadas <= set(ach.linhas) else "NAO: " + " ".join(map(str, sorted(citadas - set(ach.linhas))))),
            "fidelidade": "", "correcao_tecnica": "", "informacoes_inventadas": "", "clareza": "", "justificativa": "", "revisor": "",
        })

with (a.saida / "planilha_revisao.csv").open("w", newline="", encoding="utf-8-sig") as f:  # utf-8-sig: Excel abre com acentos
    w = csv.DictWriter(f, fieldnames=campos)
    w.writeheader()
    w.writerows(linhas_csv)
print(f"{len(linhas_csv)} linhas em {a.saida / 'planilha_revisao.csv'}")
