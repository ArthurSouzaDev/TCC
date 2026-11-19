"""Entrada da interface: um ou vários arquivos .java (ou um .zip de projeto) analisados numa execução só.

Os arquivos são gravados numa pasta temporária só para o scanner ler; no relatório aparecem com o nome
original (caminho relativo), nunca com o caminho temporário. Nenhuma decisão de segurança é tomada aqui.
"""

from __future__ import annotations

import io
import tempfile
import zipfile
from pathlib import Path, PurePosixPath

from .scanner import analisar_pasta
from pydantic import ValidationError

from .schemas import Interpretacao, RelatorioExecucao

MAX_ARQUIVOS = 500
MAX_BYTES = 20 * 1024 * 1024  # total descompactado (proteção contra zip-bomba)


class EntradaInvalida(ValueError):
    pass


def nome_seguro(nome: str) -> str | None:
    """Caminho relativo sem '..', raiz ou letra de unidade; None se não sobrar nada."""
    partes = [p for p in PurePosixPath(nome.replace("\\", "/")).parts
              if p not in ("", ".", "..", "/") and not p.endswith(":")]
    return "/".join(partes) or None


def adicionar(arquivos: dict[str, str], nome: str, texto: str) -> None:
    """Acrescenta sem sobrescrever: nomes repetidos ganham ' (2)', ' (3)'..."""
    base, n = nome, 2
    while nome in arquivos:
        p = PurePosixPath(base)
        nome = str(p.with_name(f"{p.stem} ({n}){p.suffix}"))
        n += 1
    arquivos[nome] = texto


def ler_zip(dados: bytes) -> dict[str, str]:
    """Extrai só os .java de um zip (em memória), com nomes relativos seguros."""
    saida: dict[str, str] = {}
    total = 0
    try:
        zf = zipfile.ZipFile(io.BytesIO(dados))
    except zipfile.BadZipFile as e:
        raise EntradaInvalida("arquivo .zip inválido") from e
    with zf:
        for info in zf.infolist():
            if info.is_dir() or not info.filename.lower().endswith(".java"):
                continue
            nome = nome_seguro(info.filename)
            if nome is None:
                continue
            total += info.file_size
            if total > MAX_BYTES or len(saida) >= MAX_ARQUIVOS:
                raise EntradaInvalida(f"zip grande demais (limite: {MAX_ARQUIVOS} arquivos .java e "
                                      f"{MAX_BYTES // (1024 * 1024)} MB descompactados)")
            adicionar(saida, nome, zf.read(info).decode("utf-8", "replace"))
    return saida


def analisar_textos(arquivos: dict[str, str], regras: list[str] | None = None) -> RelatorioExecucao:
    """Analisa {nome relativo: código} numa execução só; o relatório usa os nomes originais."""
    if not arquivos:
        raise EntradaInvalida("nenhum arquivo .java para analisar")
    with tempfile.TemporaryDirectory() as tmp:
        raiz = Path(tmp)
        for nome, texto in arquivos.items():
            destino = raiz / nome
            destino.parent.mkdir(parents=True, exist_ok=True)
            destino.write_text(texto, encoding="utf-8")
        rel = analisar_pasta(raiz if len(arquivos) > 1 else raiz / next(iter(arquivos)), regras)
    prefixo = raiz.as_posix().rstrip("/") + "/"
    arquivos_rel = [a.model_copy(update={"arquivo": a.arquivo.removeprefix(prefixo)}) for a in rel.arquivos]
    entrada = next(iter(arquivos)) if len(arquivos) == 1 else f"{len(arquivos)} arquivos enviados pela interface"
    return rel.model_copy(update={"arquivos": arquivos_rel, "entrada": entrada})


def abrir_relatorio_salvo(dados: bytes) -> tuple[RelatorioExecucao, Interpretacao | None, dict[str, str]]:
    """Relatório JSON salvo pela interface -> (relatório sem os campos de exportação, interpretação da IA ou None,
    código-fonte {arquivo: texto}). #55

    Relatórios antigos, sem `interpretacao_ia` ou sem `codigos_fonte`, também são aceitos (código vazio).
    Levanta EntradaInvalida se não for um relatório deste scanner."""
    try:
        carregado = RelatorioExecucao.model_validate_json(dados)
    except (ValidationError, ValueError) as e:
        raise EntradaInvalida(f"não é um relatório deste scanner ({str(e).splitlines()[0][:120]})") from e
    rel = carregado.model_copy(update={"interpretacao_ia": None, "codigos_fonte": None, "plano_de_correcao": None})
    return rel, carregado.interpretacao_ia, dict(carregado.codigos_fonte or {})
