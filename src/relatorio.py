"""Exportação do relatório técnico: JSON (lido pela IA) e CSV (planilhas para pessoas).

O JSON é o registro técnico completo. Os CSVs são para trabalhar no Excel:
- achados.csv: planilha de triagem e correção, um achado por linha, com o código da linha, o que significa,
  como corrigir, categoria OWASP e colunas em branco para acompanhar (Situação, Responsável, Observações);
- relatorio.csv: o que foi e o que não foi analisado em cada arquivo, em linguagem simples.

Formato: separador ';' e UTF-8 com BOM, para o Excel em português abrir direto em colunas e com acentos.
Os textos de significado e correção vêm de src/regras/guia.py (fixos, sem IA); a explicação da IA só entra
se for passada.
"""

from __future__ import annotations

import csv
from pathlib import Path

from .regras.guia import GUIA
from .schemas import Interpretacao, RelatorioExecucao

SEP = ";"
SITUACAO_INICIAL = "a verificar"
RESULTADO = {
    "concluido": "Analisado por completo",
    "parcial": "Análise incompleta (não garante que esteja seguro)",
    "erro_parsing": "Não analisado: erro de sintaxe no arquivo",
    "nao_suportado": "Não analisado: construção Java não suportada",
    "erro_interno": "Não analisado: erro interno do scanner",
}
COLUNAS_ACHADOS = ["ID", "Vulnerabilidade", "Regra", "CWE", "Categoria OWASP Top 10", "Arquivo", "Método",
                   "Linha", "Todas as linhas", "Código na linha", "Evidência", "Por que foi sinalizado", "Fonte",
                   "Destino", "Caminho do dado", "O que significa", "Como corrigir", "Referência",
                   "Explicação da IA", "Correção sugerida pela IA", "Código corrigido pela IA (não verificado)", "Situação", "Responsável", "Observações"]
COLUNAS_ARQUIVOS = ["Arquivo", "Resultado", "Estado (técnico)", "Achados", "IDs dos achados", "Regras executadas",
                    "O que não foi analisado", "Erro", "Hash SHA-256"]
COLUNAS_LIMITACOES = ["Arquivo", "Linha", "Regra", "Método", "Motivo"]


def _nome_regra(regra_id: str) -> str:
    from .regras import REGRAS  # import local: evita ciclo regras -> relatorio
    r = REGRAS.get(regra_id)
    return r.nome if r else regra_id


def _linhas_fonte(arquivo: str, codigos: dict[str, str] | None) -> list[str]:
    if codigos and arquivo in codigos:
        return codigos[arquivo].splitlines()
    p = Path(arquivo)
    return p.read_text(encoding="utf-8", errors="replace").splitlines() if p.exists() else []


def linhas_achados(rel: RelatorioExecucao, codigos: dict[str, str] | None = None,
                   interp: Interpretacao | None = None) -> list[dict]:
    """Uma linha por achado. `codigos` (arquivo -> texto) é usado quando o arquivo não está mais no disco."""
    explic = {e.id_achado: e for e in interp.explicacoes} if interp else {}
    linhas = []
    for a in rel.arquivos:
        fonte = _linhas_fonte(a.arquivo, codigos)
        for x in a.achados:
            g = GUIA.get(x.regra, {})
            linha = x.linhas[-1]
            if g.get("tipo") == "padrão":
                caminho = "não se aplica (regra de padrão)"
            else:  # o percurso já começa na fonte; sem percurso, a fonte vai direto ao destino
                passos = [p.replace(" <- ", " recebe ") for p in x.percurso] or [x.fonte]
                caminho = " → ".join([*passos, x.destino])
            linhas.append({
                "ID": x.id, "Vulnerabilidade": _nome_regra(x.regra), "Regra": x.regra, "CWE": f"CWE-{x.cwe}",
                "Categoria OWASP Top 10": g.get("owasp", ""), "Arquivo": a.arquivo, "Método": x.metodo,
                "Linha": linha, "Todas as linhas": ", ".join(map(str, x.linhas)),
                "Código na linha": fonte[linha - 1].strip() if 0 < linha <= len(fonte) else "",
                "Evidência": x.evidencia, "Por que foi sinalizado": x.motivo,
                "Fonte": x.fonte if g.get("tipo") != "padrão" else "não se aplica (regra de padrão)",
                "Destino": x.destino, "Caminho do dado": caminho,
                "O que significa": g.get("significado", ""), "Como corrigir": g.get("como_corrigir", ""),
                "Referência": g.get("referencia", ""),
                "Explicação da IA": explic[x.id].explicacao if x.id in explic else "",
                "Correção sugerida pela IA": (explic[x.id].correcao_sugerida or "") if x.id in explic else "",
                "Código corrigido pela IA (não verificado)": _codigo_ia(explic.get(x.id)),
                "Situação": SITUACAO_INICIAL, "Responsável": "", "Observações": "",
            })
    return linhas


def _codigo_ia(ex) -> str:
    """Código corrigido do prompt v2 com o intervalo que ele substitui; vazio se não houver."""
    if ex is None or not ex.codigo_corrigido:
        return ""
    return f"[substitui as linhas {ex.linha_inicio} a {ex.linha_fim}]\n{ex.codigo_corrigido}"


def linhas_arquivos(rel: RelatorioExecucao) -> list[dict]:
    return [{
        "Arquivo": a.arquivo, "Resultado": RESULTADO.get(a.estado, a.estado), "Estado (técnico)": a.estado,
        "Achados": len(a.achados),
        "IDs dos achados": ", ".join(f"{x.id} ({_nome_regra(x.regra)}, linha {x.linhas[-1]})" for x in a.achados),
        "Regras executadas": ", ".join(r.split("@")[0] for r in a.regras_executadas),
        "O que não foi analisado": "; ".join(
            f"linha {l.linha}" + (f" ({l.regra})" if l.regra else "") + f": {l.motivo}" for l in a.limitacoes),
        "Erro": a.erro or "", "Hash SHA-256": a.hash_arquivo.removeprefix("sha256:"),
    } for a in rel.arquivos]


def linhas_limitacoes(rel: RelatorioExecucao) -> list[dict]:
    return [{"Arquivo": a.arquivo, "Linha": l.linha, "Regra": l.regra or "todas", "Método": l.metodo,
             "Motivo": l.motivo} for a in rel.arquivos for l in a.limitacoes]


def resumo_execucao(rel: RelatorioExecucao) -> list[tuple[str, object]]:
    c = rel.cobertura
    return [
        ("Execução", rel.execucao_id), ("Iniciado em", rel.iniciado_em), ("Versão do scanner", rel.versao_scanner),
        ("Regras executadas", ", ".join(rel.versoes_regras)), ("Entrada", rel.entrada),
        ("Arquivos analisados", c.total), ("Analisados por completo", c.concluido),
        ("Análise incompleta (parcial)", c.parcial), ("Erro de sintaxe", c.erro_parsing),
        ("Construção não suportada", c.nao_suportado), ("Erro interno", c.erro_interno),
        ("Total de achados", sum(len(a.achados) for a in rel.arquivos)),
        ("Total de limitações", sum(len(a.limitacoes) for a in rel.arquivos)),
        *(("Aviso", aviso) for aviso in rel.limitacoes_gerais),
    ]


def _escrever(caminho: Path, colunas: list[str], linhas: list[dict]) -> None:
    with caminho.open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, fieldnames=colunas, delimiter=SEP)
        w.writeheader()
        w.writerows(linhas)


def com_ia(rel: RelatorioExecucao, interp: Interpretacao | None) -> RelatorioExecucao:
    """Cópia do relatório com a explicação da IA no campo `interpretacao_ia` (#55); achados intactos."""
    return rel.model_copy(update={"interpretacao_ia": interp}) if interp is not None else rel


def exportar_json(rel: RelatorioExecucao, caminho: Path, interp: Interpretacao | None = None) -> None:
    caminho.write_text(com_ia(rel, interp).model_dump_json(indent=2), encoding="utf-8")


def exportar_csv(rel: RelatorioExecucao, caminho: Path, codigos: dict[str, str] | None = None,
                 interp: Interpretacao | None = None) -> None:
    """Relatório completo em planilha: o mesmo conteúdo do JSON, em seções separadas por uma linha em branco
    (resumo da execução, arquivos, achados, limitações e, se houver, explicação da IA)."""
    with caminho.open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f, delimiter=SEP)

        def secao(titulo, colunas, linhas):
            w.writerow([titulo])
            w.writerow(colunas)
            w.writerows([l[c] for c in colunas] for l in linhas)
            w.writerow([])

        w.writerow(["RESUMO DA EXECUÇÃO"])
        w.writerows(resumo_execucao(rel))
        w.writerow([])
        secao("ARQUIVOS", COLUNAS_ARQUIVOS, linhas_arquivos(rel))
        achados = linhas_achados(rel, codigos, interp)
        secao(f"ACHADOS ({len(achados)})" if achados else "ACHADOS (nenhum nas regras executadas)",
              COLUNAS_ACHADOS, achados)
        lim = linhas_limitacoes(rel)
        secao(f"LIMITAÇÕES: TRECHOS NÃO ANALISADOS ({len(lim)})" if lim else "LIMITAÇÕES (nenhuma)",
              COLUNAS_LIMITACOES, lim)
        if interp:
            w.writerow(["EXPLICAÇÃO DA IA"])
            w.writerows([("Modelo", interp.modelo), ("Versão do prompt", interp.versao_prompt), ("Status", interp.status), ("Tempo (s)", interp.tempo_s),
                         ("Tentativas", interp.tentativas), ("Erro", interp.erro or ""),
                         *(("Rejeitado/pendente", m) for m in interp.rejeitadas)])
            w.writerow(["Observação", "As explicações estão na seção ACHADOS. A IA não cria nem altera achados."])


def exportar_csv_achados(rel: RelatorioExecucao, caminho: Path, codigos: dict[str, str] | None = None,
                         interp: Interpretacao | None = None) -> None:
    """Planilha de triagem e correção: uma linha por achado."""
    _escrever(caminho, COLUNAS_ACHADOS, linhas_achados(rel, codigos, interp))
