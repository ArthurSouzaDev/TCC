"""Interface Streamlit. Só apresenta: chama scanner e interpretador; sem lógica de detecção."""

import tempfile
from pathlib import Path

import streamlit as st

from src.config import carregar_env
from src.interpretador_ia import cliente_gemini, interpretar
from src.regras import REGRAS
from src.relatorio import exportar_csv, exportar_csv_achados, linhas_achados, linhas_arquivos
from src.scanner import analisar_pasta
from src.visualizacao import DESCRICAO, TIPO, trecho_texto

carregar_env()
st.set_page_config(page_title="Scanner Java", layout="wide")
st.title("Scanner de vulnerabilidades em Java")
st.caption("Scanner próprio (sem IA). A IA só explica achados já existentes. "
           "Estado 'parcial' ou ausência de achados NÃO significa código seguro. "
           "As páginas **Benchmark** do menu lateral tratam da avaliação do scanner no OWASP Benchmark, "
           "não do código analisado aqui.")

ESTADOS = {"concluido": "concluído", "parcial": "parcial", "erro_parsing": "erro de parsing",
           "nao_suportado": "não suportado", "erro_interno": "erro interno"}

# --- 1. código ---
st.subheader("1. Código")
exemplos = sorted(Path("exemplos_dev").rglob("*.java"))
origem = st.radio("Origem", ["Exemplo", "Colar código", "Enviar arquivo"], horizontal=True,
                  label_visibility="collapsed")
codigo, nome = "", "entrada.java"
if origem == "Exemplo" and exemplos:
    ex = st.selectbox("Exemplo", exemplos, format_func=lambda p: p.relative_to("exemplos_dev").as_posix())
    codigo, nome = ex.read_text(encoding="utf-8"), ex.name
elif origem == "Colar código":
    codigo = st.text_area("Código Java", height=250)
else:
    up = st.file_uploader("Arquivo .java", type=["java"])
    if up:
        codigo, nome = up.getvalue().decode("utf-8", "replace"), up.name
if codigo:
    with st.expander(f"Ver código ({len(codigo.splitlines())} linhas)"):
        st.code(codigo, language="java", line_numbers=True)

# --- 2. regras ---
st.subheader("2. Regras")
for rid in REGRAS:
    st.session_state.setdefault(f"regra_{rid}", True)


def marcar(ids):
    for rid in REGRAS:
        st.session_state[f"regra_{rid}"] = rid in ids


atalhos = st.columns(4)
atalhos[0].button("Todas", on_click=marcar, args=(list(REGRAS),), use_container_width=True)
atalhos[1].button("Só fluxo", on_click=marcar, args=([r for r in REGRAS if TIPO.get(r) == "fluxo"],),
                  use_container_width=True)
atalhos[2].button("Só padrão", on_click=marcar, args=([r for r in REGRAS if TIPO.get(r) == "padrão"],),
                  use_container_width=True)
atalhos[3].button("Nenhuma", on_click=marcar, args=([],), use_container_width=True)

grupos = [("fluxo", "Regras de fluxo", "Seguem a entrada do usuário até um ponto perigoso. Código com `if`, "
           "laços ou métodos auxiliares tende a ficar **parcial**."),
          ("padrão", "Regras de padrão", "Procuram o uso de uma API insegura, sem depender do caminho do dado.")]
for col, (tipo, titulo, ajuda) in zip(st.columns(2), grupos):
    with col.container(border=True):
        st.markdown(f"**{titulo}**")
        st.caption(ajuda)
        for r in (r for r in REGRAS.values() if TIPO.get(r.id) == tipo):
            st.checkbox(f"**{r.nome}** · {r.id} · CWE {r.cwe}", key=f"regra_{r.id}", help=DESCRICAO.get(r.id))

selecionadas = [rid for rid in REGRAS if st.session_state[f"regra_{rid}"]]
if len(selecionadas) == len(REGRAS):
    st.caption(f"**Revisão geral:** todas as {len(REGRAS)} regras.")
    regras = None
elif selecionadas:
    st.caption(f"**Revisão dedicada:** {len(selecionadas)} de {len(REGRAS)} regras ({', '.join(selecionadas)}).")
    regras = selecionadas
else:
    st.warning("Selecione ao menos uma regra.")
    regras = []

if st.button("Executar scanner", type="primary", disabled=not codigo or not selecionadas):
    with tempfile.TemporaryDirectory() as tmp:
        arq = Path(tmp) / Path(nome).name
        arq.write_text(codigo, encoding="utf-8")
        st.session_state["rel"] = analisar_pasta(arq, regras)
    st.session_state["rel_codigo"] = codigo
    st.session_state.pop("interp", None)

# --- 3. resultado ---
rel = st.session_state.get("rel")
if rel:
    st.subheader("3. Resultado")
    c = rel.cobertura
    achados = [x for arq in rel.arquivos for x in arq.achados]
    limitacoes = [l for arq in rel.arquivos for l in arq.limitacoes]
    estado = rel.arquivos[0].estado if len(rel.arquivos) == 1 else f"{c.concluido}/{c.total} concluídos"
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Estado da análise", ESTADOS.get(estado, estado))
    m2.metric("Achados", len(achados))
    m3.metric("Limitações", len(limitacoes))
    m4.metric("Regras executadas", len(rel.versoes_regras))
    for a in rel.arquivos:
        if a.erro:
            st.warning(f"{ESTADOS.get(a.estado, a.estado)}: {a.erro}")
    if not achados:
        if c.concluido == c.total:
            st.success("Nenhum achado nas regras executadas.")
        else:
            st.info("Nenhum achado, mas a análise é parcial: isso não indica código seguro. Veja a aba Limitações.")

    # IA: o botão fica antes das abas para a explicação aparecer em cada achado
    interp = st.session_state.get("interp")
    if achados:
        ia1, ia2 = st.columns([1, 3])
        if ia1.button("Pedir explicação à IA"):
            try:
                cliente, modelo = cliente_gemini()
                with st.spinner("Consultando a IA..."):
                    st.session_state["interp"] = interp = interpretar(rel, cliente, modelo)
            except Exception as e:  # modo sem API: o relatório continua disponível
                ia2.warning(f"IA indisponível ({e}). O relatório técnico continua válido.")
        if interp and interp.status == "falha":
            ia2.warning(f"IA indisponível: {interp.erro}. O relatório técnico continua válido.")
        elif interp:
            ia2.caption(f"Explicações de `{interp.modelo}` em cada achado, em azul. A IA não cria nem altera achados.")
    explic = {e.id_achado: e for e in interp.explicacoes} if interp else {}

    aba_ach, aba_tab, aba_lim, aba_json = st.tabs(
        [f"Achados ({len(achados)})", "Tabela", f"Limitações ({len(limitacoes)})", "JSON"])
    codigo_rel = st.session_state.get("rel_codigo", "")
    with aba_ach:
        if not achados:
            st.caption("Sem achados.")
        for x in achados:
            with st.container(border=True):
                nome_regra = REGRAS[x.regra].nome if x.regra in REGRAS else x.regra
                st.markdown(f"#### {x.id} · {nome_regra}")
                st.caption(f"{x.regra} · CWE {x.cwe} · método `{x.metodo}` · linha(s) {', '.join(map(str, x.linhas))}")
                st.markdown(f"**Por quê:** {x.motivo}")
                if x.percurso:  # regra de fluxo: mostra o caminho do dado
                    st.markdown(f"**Fonte:** `{x.fonte}`  \n**Destino:** `{x.destino}`")
                    st.markdown("**Percurso do dado:**\n" + "\n".join(f"{i}. `{p}`" for i, p in enumerate(x.percurso, 1)))
                else:
                    st.markdown(f"**Onde:** `{x.destino}`")
                if codigo_rel:
                    st.code(trecho_texto(codigo_rel, x.linhas, margem=3), language="java")
                if x.id in explic:
                    e = explic[x.id]
                    st.info(f"**Explicação da IA:** {e.explicacao}" +
                            (f"\n\n**Correção sugerida:** {e.correcao_sugerida}" if e.correcao_sugerida else ""))
        if interp:
            for m in interp.rejeitadas:
                st.caption(f"Rejeitado/pendente na resposta da IA: {m}")
    codigos = {a.arquivo: codigo_rel for a in rel.arquivos} if codigo_rel else None
    with aba_tab:
        st.markdown("**Planilha de triagem** (prévia do `achados.csv`): o que corrigir, onde e como")
        st.dataframe(linhas_achados(rel, codigos, interp), hide_index=True, use_container_width=True,
                     column_order=["ID", "Vulnerabilidade", "Categoria OWASP Top 10", "Linha", "Código na linha",
                                   "Como corrigir", "Situação"],
                     column_config={"Código na linha": st.column_config.TextColumn(width="large"),
                                    "Como corrigir": st.column_config.TextColumn(width="large")})
        st.caption("No arquivo baixado vêm todas as colunas: arquivo, método, linhas, evidência, fonte, destino, "
                   "caminho do dado, o que significa, referência, explicação da IA (se pedida), Responsável e Observações.")
        st.markdown("**Arquivos**: o que foi e o que não foi analisado")
        st.dataframe(linhas_arquivos(rel), hide_index=True, use_container_width=True)
    with aba_lim:
        if not limitacoes:
            st.caption("Nenhuma limitação: tudo o que as regras precisavam foi analisado.")
        else:
            st.caption("Trechos que o scanner não conseguiu analisar. Eles podem esconder achados.")
            st.dataframe([{"linha": l.linha, "regra": l.regra or "todas", "método": l.metodo, "motivo": l.motivo}
                          for l in limitacoes], hide_index=True, use_container_width=True)
    with aba_json:
        st.caption("Relatório técnico completo, o mesmo enviado à IA. Clique nas setas para abrir ou fechar.")
        st.json(rel.model_dump(), expanded=3)

    # --- exportar ---
    st.subheader("4. Exportar")
    with tempfile.TemporaryDirectory() as tmp:
        exportar_csv_achados(rel, Path(tmp) / "a.csv", codigos, interp)
        exportar_csv(rel, Path(tmp) / "r.csv", codigos, interp)
        csv_achados, csv_completo = (Path(tmp) / "a.csv").read_bytes(), (Path(tmp) / "r.csv").read_bytes()
    st.caption("Os CSVs abrem direto no Excel em português (separador `;`, acentos preservados).")
    e1, e2, e3, e4 = st.columns(4)
    e1.download_button("Relatório completo (CSV)", csv_completo, "relatorio.csv", "text/csv", type="primary",
                       help="Tudo o que está no JSON, em seções: resumo da execução, arquivos, achados (com código, "
                            "o que significa e como corrigir), limitações e, se pedida, a explicação da IA.")
    e2.download_button("Relatório técnico (JSON)", rel.model_dump_json(indent=2), "relatorio.json", "application/json")
    e3.download_button("Só achados, para triagem (CSV)", csv_achados, "achados.csv", "text/csv",
                       help="Uma tabela simples, um achado por linha, boa para filtrar e marcar Situação/Responsável.")
    if interp:
        e4.download_button("Explicação JSON", interp.model_dump_json(indent=2), "explicacao.json", "application/json")
