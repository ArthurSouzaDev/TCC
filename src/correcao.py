"""Correção de código sugerida pela IA: aplicar numa CÓPIA do texto e mostrar a diferença. Issue #46.

Nada aqui altera arquivos nem decide se a correção é boa: só monta o texto corrigido e o diff para a pessoa ler.
A verificação (compilar e rodar o scanner de novo) é a fase "corrigir → verificar" (#50).
"""

from __future__ import annotations

import difflib


def trecho_numerado(codigo: str, linhas: list[int], margem: int = 5) -> tuple[int, int, str]:
    """Linhas `min(linhas)-margem` a `max(linhas)+margem` do código, numeradas como no arquivo.

    Devolve (primeira, última, texto). É o que a IA recebe e o único intervalo que ela pode reescrever."""
    todas = codigo.splitlines()
    if not todas:
        return 1, 0, ""
    inicio = max(1, min(linhas) - margem)
    fim = min(len(todas), max(linhas) + margem)
    largura = len(str(fim))
    texto = "\n".join(f"{n:>{largura}} | {todas[n - 1]}" for n in range(inicio, fim + 1))
    return inicio, fim, texto


def aplicar(codigo: str, linha_inicio: int, linha_fim: int, novo: str) -> str:
    """Novo texto do arquivo com as linhas `linha_inicio..linha_fim` (1-based, inclusivas) trocadas por `novo`.

    O texto original não é modificado. Levanta ValueError se o intervalo não existir no arquivo."""
    linhas = codigo.splitlines(keepends=True)
    if not (1 <= linha_inicio <= linha_fim <= len(linhas)):
        raise ValueError(f"intervalo {linha_inicio}-{linha_fim} fora do arquivo (1-{len(linhas)})")
    quebra = "\r\n" if linhas[0].endswith("\r\n") else "\n"
    novas = [l + quebra for l in novo.strip("\r\n").splitlines()]
    return "".join(linhas[: linha_inicio - 1] + novas + linhas[linha_fim:])


def diff(original: str, corrigido: str, nome: str = "arquivo.java") -> str:
    """Diff unificado (formato do `git diff`) entre o original e o corrigido."""
    return "".join(difflib.unified_diff(
        original.splitlines(keepends=True), corrigido.splitlines(keepends=True),
        fromfile=f"a/{nome}", tofile=f"b/{nome}", n=2,
    ))


def com_imports(codigo: str, imports: list[str]) -> str:
    """Código com os `import` que faltam, logo depois do último import (ou do `package`, ou no início).

    `imports` no formato "java.security.SecureRandom" (sem `import` nem `;`). Os já presentes não se repetem;
    o texto original não é modificado."""
    linhas = codigo.splitlines(keepends=True)
    quebra = "\r\n" if linhas and linhas[0].endswith("\r\n") else "\n"
    presentes = {l.strip().removeprefix("import").strip().rstrip(";").strip()
                 for l in linhas if l.lstrip().startswith("import ")}
    novos = [f"import {i};{quebra}" for i in dict.fromkeys(imports) if i not in presentes]
    if not novos:
        return codigo
    pos = 0
    for n, l in enumerate(linhas):
        if l.lstrip().startswith(("import ", "package ")):
            pos = n + 1
    return "".join(linhas[:pos] + novos + linhas[pos:])
