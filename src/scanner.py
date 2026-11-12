"""Coordenador do scanner. Funciona sem IA e sem internet.

Uso: python -m src.scanner pasta_ou_arquivo [--saida pasta] [--regras SQLI001 ...]
"""

from __future__ import annotations

import argparse
import hashlib
import sys
from datetime import datetime
from pathlib import Path

from .fluxo import analisar_fluxo
from .parser_java import ErroParsing, parsear
from .regras import selecionar
from .schemas import Achado, Cobertura, Limitacao, RelatorioArquivo, RelatorioExecucao

VERSAO = "0.1.0"
ESTADOS = ("concluido", "parcial", "erro_parsing", "nao_suportado", "erro_interno")


def analisar_codigo(
    codigo: str, arquivo: str = "<memoria>", regras: list[str] | None = None
) -> RelatorioArquivo:
    """Analisa um código Java. `regras=None` executa todas as regras registradas."""
    escolhidas = selecionar(regras)
    base = dict(
        arquivo=arquivo,
        hash_arquivo="sha256:" + hashlib.sha256(codigo.encode("utf-8")).hexdigest(),
        regras_executadas=[f"{r.id}@{r.versao}" for r in escolhidas],
    )
    try:
        java = parsear(codigo)
    except ErroParsing as e:
        return RelatorioArquivo(**base, estado="erro_parsing", erro=str(e))

    if not java.metodos:
        return RelatorioArquivo(
            **base, estado="nao_suportado",
            limitacoes=[Limitacao(metodo="", linha=1, motivo="nenhum método com corpo encontrado")],
        )

    achados: list[Achado] = []
    limitacoes: list[Limitacao] = []
    for metodo in java.metodos:
        for regra in escolhidas:
            # um fluxo por regra: fontes e sanitizadores de uma regra não afetam as outras
            fluxo = analisar_fluxo(metodo, [regra.fonte], [regra.sanitizador])
            resultado = regra.analisar(metodo, fluxo)
            achados.extend(resultado.achados)
            limitacoes.extend(resultado.limitacoes)

    achados.sort(key=lambda a: a.linhas[-1])
    achados = [a.model_copy(update={"id": f"F-{i:04d}"}) for i, a in enumerate(achados, 1)]
    limitacoes = list(dict.fromkeys(limitacoes))
    estado = "parcial" if limitacoes else "concluido"
    return RelatorioArquivo(**base, estado=estado, achados=achados, limitacoes=limitacoes)


def analisar_arquivo(caminho: Path, regras: list[str] | None = None) -> RelatorioArquivo:
    """Analisa um arquivo; qualquer falha fica registrada, não derruba quem chamou."""
    try:
        codigo = caminho.read_text(encoding="utf-8", errors="replace")
        return analisar_codigo(codigo, caminho.as_posix(), regras)
    except Exception as e:  # isolamento: um arquivo ruim não pode derrubar o lote
        return RelatorioArquivo(
            arquivo=caminho.as_posix(), hash_arquivo="", estado="erro_interno",
            regras_executadas=[], erro=f"{type(e).__name__}: {e}",
        )


def analisar_pasta(entrada: Path, regras: list[str] | None = None) -> RelatorioExecucao:
    arquivos = [entrada] if entrada.is_file() else sorted(entrada.rglob("*.java"))
    relatorios = [analisar_arquivo(a, regras) for a in arquivos]

    # IDs únicos em toda a execução (a IA valida respostas contra eles)
    contador = 0
    finais: list[RelatorioArquivo] = []
    for r in relatorios:
        novos: list[Achado] = []
        for a in r.achados:
            contador += 1
            novos.append(a.model_copy(update={"id": f"F-{contador:04d}"}))
        finais.append(r.model_copy(update={"achados": novos}))

    contagem = {e: sum(1 for r in finais if r.estado == e) for e in ESTADOS}
    agora = datetime.now().astimezone()
    return RelatorioExecucao(
        execucao_id=agora.strftime("%Y%m%dT%H%M%S"),
        iniciado_em=agora.isoformat(timespec="seconds"),
        versao_scanner=VERSAO,
        versoes_regras=[f"{r.id}@{r.versao}" for r in selecionar(regras)],
        entrada=entrada.as_posix(),
        arquivos=finais,
        cobertura=Cobertura(total=len(finais), **contagem),
    )


def main(argv: list[str] | None = None) -> int:
    from .relatorio import exportar_csv, exportar_csv_achados, exportar_json

    p = argparse.ArgumentParser(prog="python -m src.scanner", description="Scanner de vulnerabilidades em Java (sem IA).")
    p.add_argument("entrada", type=Path, help="arquivo .java ou pasta")
    p.add_argument("--saida", type=Path, help="pasta para relatorio.json, relatorio.csv (relatório completo em seções) e achados.csv (tabela de triagem)")
    p.add_argument("--regras", nargs="+", help="ids das regras (padrão: todas)")
    args = p.parse_args(argv)

    if not args.entrada.exists():
        print(f"entrada não encontrada: {args.entrada}", file=sys.stderr)
        return 2
    try:
        rel = analisar_pasta(args.entrada, args.regras)
    except KeyError as e:
        print(f"{e.args[0]}", file=sys.stderr)
        return 2
    c = rel.cobertura
    print(f"{c.total} arquivo(s): {c.concluido} concluído(s), {c.parcial} parcial(is), "
          f"{c.erro_parsing} erro(s) de parsing, {c.nao_suportado} não suportado(s), "
          f"{c.erro_interno} erro(s) interno(s); "
          f"{sum(len(a.achados) for a in rel.arquivos)} achado(s)")
    if args.saida:
        args.saida.mkdir(parents=True, exist_ok=True)
        exportar_json(rel, args.saida / "relatorio.json")
        exportar_csv(rel, args.saida / "relatorio.csv")
        exportar_csv_achados(rel, args.saida / "achados.csv")
        print(f"relatórios em {args.saida}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
