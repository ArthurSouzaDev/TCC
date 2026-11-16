"""Piloto do prompt v2 (código corrigido, issue #46) com a IA real, numa ÚNICA requisição.

Analisa alguns exemplos de exemplos_dev/ (regras de fluxo e de padrão), pede explicação e código corrigido à IA e
grava em --saida: relatorio.json, interpretacao.json (prompt, resposta bruta, tempo) e resumo.md. Para cada código
corrigido, aplica a correção numa CÓPIA em memória e roda o scanner de novo (indicativo: sem compilar; a
verificação completa é a fase "corrigir → verificar", #50). Os arquivos originais não são alterados.

Uso: python tools/piloto_ia_v2.py --saida resultados/AAAA-MM-DD_piloto_ia_v2 [--env caminho/.env] [arquivos...]
"""
import argparse
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from src.config import carregar_env  # noqa: E402
from src.correcao import aplicar, diff  # noqa: E402
from src.interpretador_ia import cliente_do_provedor, interpretar, registrar  # noqa: E402
from src.relatorio import exportar_json  # noqa: E402
from src.scanner import analisar_codigo, analisar_pasta  # noqa: E402

PADRAO = [  # um por família de vulnerabilidade, todos com 1 achado conhecido
    "exemplos_dev/01_concatenado.java",          # SQLI001 (fluxo)
    "exemplos_dev/cmdi001/01_exec_concatenado.java",  # CMDI001 (fluxo)
    "exemplos_dev/xss/01_vulneravel.java",       # XSS001 (fluxo)
    "exemplos_dev/hash001/01_md5.java",          # HASH001 (padrão)
    "exemplos_dev/crypto001/01_des.java",        # CRYPTO001 (padrão)
    "exemplos_dev/cookie001/01_sem_secure.java",  # COOKIE001 (padrão)
]

ap = argparse.ArgumentParser()
ap.add_argument("arquivos", nargs="*", default=PADRAO)
ap.add_argument("--saida", type=Path, required=True)
ap.add_argument("--env", type=Path, default=Path(".env"))
a = ap.parse_args()
carregar_env(a.env)

# Uma pasta temporária com os arquivos escolhidos -> um relatório só -> uma requisição só.
from src.entrada import analisar_textos  # noqa: E402

codigos = {p: Path(p).read_text(encoding="utf-8") for p in a.arquivos}
rel = analisar_textos(codigos)
cliente, modelo = cliente_do_provedor()
interp = interpretar(rel, cliente, modelo, tentativas=1, codigos=codigos)

a.saida.mkdir(parents=True, exist_ok=True)
exportar_json(rel, a.saida / "relatorio.json")
registrar(interp, a.saida / "interpretacao.json")

explic = {e.id_achado: e for e in interp.explicacoes}
linhas = [f"# Piloto do prompt v2 ({modelo})", "",
          f"Status: **{interp.status}** · tempo {interp.tempo_s} s · tentativas {interp.tentativas} · "
          f"prompt {interp.versao_prompt}" + (f" · erro: `{interp.erro}`" if interp.erro else ""), ""]
linhas += [f"- Rejeitado/pendente: {m}" for m in interp.rejeitadas]
linhas += ["", "| Achado | Arquivo | Regra | Código corrigido? | Achado da regra sumiu (scanner, sem compilar)? | Estado após |",
           "|---|---|---|---|---|---|"]
detalhes = []
for arq in rel.arquivos:
    for x in arq.achados:
        e = explic.get(x.id)
        if e is None or not e.codigo_corrigido:
            linhas.append(f"| {x.id} | `{arq.arquivo}` | {x.regra} | {'sem explicação' if e is None else 'não'} | n/a | n/a |")
            continue
        try:
            novo = aplicar(codigos[arq.arquivo], e.linha_inicio, e.linha_fim, e.codigo_corrigido)
        except ValueError as erro:
            linhas.append(f"| {x.id} | `{arq.arquivo}` | {x.regra} | sim, inaplicável ({erro}) | n/a | n/a |")
            continue
        depois = analisar_codigo(novo, arq.arquivo, [x.regra])
        sumiu = "sim" if not depois.achados else "**não**"
        linhas.append(f"| {x.id} | `{arq.arquivo}` | {x.regra} | sim (linhas {e.linha_inicio}-{e.linha_fim}) | {sumiu} | {depois.estado} |")
        detalhes += [f"## {x.id} · {x.regra} · `{arq.arquivo}`", "", f"**Explicação:** {e.explicacao}", "",
                     f"**Correção:** {e.correcao_sugerida}", "", "```diff", diff(codigos[arq.arquivo], novo, arq.arquivo).rstrip(), "```", ""]
linhas += ["", "Revisão humana pendente: o scanner não sinalizar mais NÃO prova que a correção está certa "
           "(ela pode não compilar ou mudar o comportamento).", ""] + detalhes
(a.saida / "resumo.md").write_text("\n".join(linhas) + "\n", encoding="utf-8")
print("\n".join(linhas[:12 + len(rel.arquivos)]))
