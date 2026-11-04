"""Avaliador: compara achados do scanner com o gabarito do OWASP Benchmark.

É o ÚNICO módulo que lê o gabarito. As regras nunca o consultam.

Critério de contagem (ver docs/decisoes.md):
- há achado                         -> positivo previsto (TP se vulnerável, FP se não)
- sem achado e estado 'concluido'   -> negativo previsto (TN se seguro, FN se vulnerável)
- sem achado e estado diferente     -> NÃO avaliado (parcial, erro, não suportado); só entra na cobertura
"""

from __future__ import annotations

import csv
from dataclasses import dataclass
from pathlib import Path

from .schemas import RelatorioExecucao


@dataclass(frozen=True)
class Metricas:
    tp: int
    fp: int
    tn: int
    fn: int
    total_planejado: int

    @property
    def avaliados(self) -> int:
        return self.tp + self.fp + self.tn + self.fn

    @staticmethod
    def _div(a: float, b: float) -> float | None:
        return a / b if b else None

    @property
    def precisao(self) -> float | None:
        return self._div(self.tp, self.tp + self.fp)

    @property
    def recall(self) -> float | None:
        return self._div(self.tp, self.tp + self.fn)

    @property
    def f1(self) -> float | None:
        p, r = self.precisao, self.recall
        return self._div(2 * p * r, p + r) if p is not None and r is not None else None

    @property
    def taxa_fp(self) -> float | None:
        return self._div(self.fp, self.fp + self.tn)

    @property
    def cobertura(self) -> float | None:
        return self._div(self.avaliados, self.total_planejado)

    def como_dict(self) -> dict:
        return {
            "TP": self.tp, "FP": self.fp, "TN": self.tn, "FN": self.fn,
            "avaliados": self.avaliados, "total_planejado": self.total_planejado,
            "precisao": self.precisao, "recall": self.recall, "f1": self.f1,
            "taxa_fp": self.taxa_fp, "cobertura": self.cobertura,
        }


def carregar_gabarito(csv_gabarito: Path, cwe: int = 89) -> dict[str, bool]:
    """Lê o expectedresults do Benchmark: nome_do_teste -> é vulnerável de verdade."""
    gabarito: dict[str, bool] = {}
    with csv_gabarito.open(encoding="utf-8") as f:
        for linha in csv.reader(f):
            if not linha or linha[0].startswith("#") or len(linha) < 4:
                continue
            if int(linha[3]) == cwe:
                gabarito[linha[0].strip()] = linha[2].strip().lower() == "true"
    return gabarito


def contar(previsto: dict[str, tuple[bool, bool]], gabarito: dict[str, bool]) -> Metricas:
    """previsto: caso -> (tem_achado, analise_concluida). Casos ausentes contam só na cobertura."""
    tp = fp = tn = fn = 0
    for caso, real in gabarito.items():
        if caso not in previsto:
            continue
        achado, concluida = previsto[caso]
        if achado:
            if real:
                tp += 1
            else:
                fp += 1
        elif concluida:
            if real:
                fn += 1
            else:
                tn += 1
    return Metricas(tp, fp, tn, fn, total_planejado=len(gabarito))


def avaliar(rel: RelatorioExecucao, gabarito: dict[str, bool]) -> Metricas:
    previsto = {
        Path(a.arquivo).stem: (bool(a.achados), a.estado == "concluido") for a in rel.arquivos
    }
    return contar(previsto, gabarito)
