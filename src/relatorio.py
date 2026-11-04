"""Exportação do relatório técnico: JSON (lido pela IA) e CSV (planilhas de avaliação)."""

from __future__ import annotations

import csv
from pathlib import Path

from .schemas import RelatorioExecucao


def exportar_json(rel: RelatorioExecucao, caminho: Path) -> None:
    caminho.write_text(rel.model_dump_json(indent=2), encoding="utf-8")


def exportar_csv(rel: RelatorioExecucao, caminho: Path) -> None:
    """Uma linha por arquivo."""
    with caminho.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["arquivo", "estado", "n_achados", "ids_achados", "linhas_destino", "n_limitacoes", "erro"])
        for a in rel.arquivos:
            w.writerow([
                a.arquivo, a.estado, len(a.achados),
                " ".join(x.id for x in a.achados),
                " ".join(str(x.linhas[-1]) for x in a.achados),
                len(a.limitacoes), a.erro or "",
            ])
