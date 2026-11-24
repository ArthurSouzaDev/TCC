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
import json
import os
from pathlib import Path

from .regras.guia import GUIA
from .schemas import Interpretacao, ItemCorrecao, RelatorioExecucao

SEP = ";"
SITUACAO_INICIAL = "a verificar"
RESULTADO = {
    "concluido": "Analisado por completo",
    "parcial": "Análise incompleta (não garante que esteja seguro)",
    "erro_parsing": "Não analisado: erro de sintaxe no arquivo",
    "nao_suportado": "Não analisado: construção Java não suportada",
    "erro_interno": "Não analisado: erro interno do scanner",
}
# Ordem pensada para "o que preciso corrigir" (19/11/2026): onde, o código, a correção (IA e orientação fixa) e o
# acompanhamento primeiro; detalhes técnicos no fim. Os nomes das colunas não mudaram.
COLUNAS_ACHADOS = ["ID", "Vulnerabilidade", "Arquivo", "Linha", "Código na linha", "Por que foi sinalizado",
                   "Correção sugerida pela IA", "Código corrigido pela IA (não verificado)",
                   "Imports necessários (IA)", "Explicação da IA",
                   "Como corrigir", "Situação", "Responsável", "Observações",
                   "Categoria OWASP Top 10", "Regra", "CWE", "Método", "Todas as linhas", "Evidência", "Fonte",
                   "Destino", "Caminho do dado", "O que significa", "Referência"]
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
                "Imports necessários (IA)": ", ".join(explic[x.id].imports) if x.id in explic else "",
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


def plano_de_correcao(rel: RelatorioExecucao, codigos: dict[str, str] | None = None,
                      interp: Interpretacao | None = None) -> list[ItemCorrecao]:
    """Um item por achado, com a correção da IA quando houver e a orientação fixa da regra sempre."""
    explic = {e.id_achado: e for e in interp.explicacoes} if interp else {}
    itens = []
    for l in linhas_achados(rel, codigos, interp):
        e = explic.get(l["ID"])
        resumo_ia = e.correcao_sugerida if e and e.correcao_sugerida else None
        itens.append(ItemCorrecao(
            id_achado=l["ID"], vulnerabilidade=l["Vulnerabilidade"], arquivo=l["Arquivo"], linha=l["Linha"],
            codigo_atual=l["Código na linha"], por_que=l["Por que foi sinalizado"],
            o_que_fazer=resumo_ia or l["Como corrigir"],
            codigo_corrigido=e.codigo_corrigido if e else None,
            substitui_linhas=f"{e.linha_inicio} a {e.linha_fim}" if e and e.codigo_corrigido else None,
            explicacao_ia=e.explicacao if e else None, orientacao_da_regra=l["Como corrigir"],
            origem_da_sugestao=f"IA ({interp.modelo}), não verificada" if e else "orientação fixa da regra",
            imports_necessarios=list(e.imports) if e else []))
    return itens


def com_ia(rel: RelatorioExecucao, interp: Interpretacao | None,
           codigos: dict[str, str] | None = None) -> RelatorioExecucao:
    """Cópia do relatório com a explicação da IA em `interpretacao_ia` (#55), o código-fonte em `codigos_fonte`
    (só dos arquivos do relatório) e, no topo, o `plano_de_correcao`. Achados intactos; sem IA nem código (ex.:
    linha de comando, Benchmark), devolve `rel` sem mudança."""
    extra: dict = {}
    if interp is not None:
        extra["interpretacao_ia"] = interp
    nomes = {a.arquivo for a in rel.arquivos}
    if codigos and (fonte := {n: t for n, t in codigos.items() if n in nomes}):
        extra["codigos_fonte"] = fonte
    if extra and any(a.achados for a in rel.arquivos):
        extra["plano_de_correcao"] = plano_de_correcao(rel, codigos, interp)
    return rel.model_copy(update=extra) if extra else rel


def exportar_json(rel: RelatorioExecucao, caminho: Path, interp: Interpretacao | None = None,
                  codigos: dict[str, str] | None = None) -> None:
    caminho.write_text(com_ia(rel, interp, codigos).model_dump_json(indent=2), encoding="utf-8")


# Gravação automática (pedido do autor, 18/11): cada explicação da IA gerada na interface fica guardada com o
# código-fonte, para ser consultada depois em "Abrir relatório salvo". Contém o código analisado: fica fora do Git.
PASTA_EXECUCOES = Path("resultados/execucoes")  # EXECUCOES_DIR no .env troca a pasta


def _pasta_execucoes(pasta: Path | None) -> Path:
    return pasta or Path(os.environ.get("EXECUCOES_DIR") or PASTA_EXECUCOES)


def salvar_execucao(rel: RelatorioExecucao, interp: Interpretacao | None, codigos: dict[str, str] | None,
                    pasta: Path | None = None) -> Path:
    """Grava `<pasta>/<execucao_id>/` com relatorio.json (IA + código-fonte), relatorio.csv e achados.csv.

    A mesma execução gravada de novo (ex.: pedir a explicação outra vez) substitui a anterior, mas mantém a
    triagem já feita no achados.csv (Situação, Responsável, Observações)."""
    from .leitor_achados import EDITAVEIS, CsvInvalido, aplicar_edicoes, gravar, ler  # local: evita ciclo

    destino = _pasta_execucoes(pasta) / rel.execucao_id
    destino.mkdir(parents=True, exist_ok=True)
    triagem = {}
    if (destino / "achados.csv").exists():
        try:
            triagem = {l["ID"]: {c: l[c] for c in EDITAVEIS} for l in ler((destino / "achados.csv").read_bytes())}
        except (CsvInvalido, OSError):
            triagem = {}
    exportar_json(rel, destino / "relatorio.json", interp, codigos)
    exportar_csv(rel, destino / "relatorio.csv", codigos, interp)
    linhas = linhas_achados(rel, codigos, interp)
    gravar(aplicar_edicoes(linhas, triagem) if triagem else linhas, destino / "achados.csv")
    return destino


def listar_execucoes(pasta: Path | None = None) -> list[dict]:
    """Execuções gravadas, da mais recente para a mais antiga: caminho do relatorio.json e um resumo para a lista.
    Arquivos ilegíveis são ignorados."""
    saida = []
    for arq in sorted(_pasta_execucoes(pasta).glob("*/relatorio.json"), key=lambda p: p.parent.name, reverse=True):
        try:
            d = json.loads(arq.read_text(encoding="utf-8"))
            ia = d.get("interpretacao_ia") or {}
            saida.append({"caminho": arq, "iniciado_em": d["iniciado_em"], "entrada": d["entrada"],
                          "achados": sum(len(a.get("achados", [])) for a in d["arquivos"]),
                          "modelo": ia.get("modelo"), "com_codigo": bool(d.get("codigos_fonte"))})
        except (OSError, ValueError, KeyError, TypeError):
            continue
    return saida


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
            w.writerows([("Modelo", interp.modelo),
                         *((("Modelo principal falhou (resposta do reserva)", interp.falha_modelo_principal),)
                           if interp.falha_modelo_principal else ()), ("Versão do prompt", interp.versao_prompt), ("Status", interp.status), ("Tempo (s)", interp.tempo_s),
                         ("Tentativas", interp.tentativas), ("Erro", interp.erro or ""),
                         *(("Rejeitado/pendente", m) for m in interp.rejeitadas),
                         *(("Aviso", m) for m in interp.avisos)])
            w.writerow(["Observação", "As explicações estão na seção ACHADOS. A IA não cria nem altera achados."])


def exportar_csv_achados(rel: RelatorioExecucao, caminho: Path, codigos: dict[str, str] | None = None,
                         interp: Interpretacao | None = None) -> None:
    """Planilha de triagem e correção: uma linha por achado."""
    _escrever(caminho, COLUNAS_ACHADOS, linhas_achados(rel, codigos, interp))
