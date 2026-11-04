"""Interface Streamlit. Só apresenta: chama scanner e interpretador; sem lógica de detecção."""

import io
import tempfile
from pathlib import Path

import streamlit as st

from src.config import carregar_env
from src.interpretador_ia import cliente_gemini, interpretar
from src.regras import REGRAS
from src.relatorio import exportar_csv
from src.scanner import analisar_pasta

carregar_env()
st.set_page_config(page_title="Scanner SQLi Java", layout="wide")
st.title("Scanner SQLi para Java")
st.caption("Scanner próprio (sem IA). A IA só explica achados já existentes. "
           "Estado 'parcial' ou ausência de achados NÃO significa código seguro.")

# --- entrada ---
exemplos = sorted(Path("exemplos_dev").glob("*.java"))
origem = st.radio("Código", ["Exemplo", "Colar código", "Enviar arquivo"], horizontal=True)
codigo, nome = "", "entrada.java"
if origem == "Exemplo" and exemplos:
    ex = st.selectbox("Exemplo", exemplos, format_func=lambda p: p.name)
    codigo, nome = ex.read_text(encoding="utf-8"), ex.name
elif origem == "Colar código":
    codigo = st.text_area("Código Java", height=250)
else:
    up = st.file_uploader("Arquivo .java", type=["java"])
    if up:
        codigo, nome = up.getvalue().decode("utf-8", "replace"), up.name
if codigo:
    st.code(codigo, language="java")

# --- revisão ---
modo = st.radio("Tipo de revisão", ["Geral", "Dedicada"], horizontal=True)
disponiveis = [f"{r.id} (CWE {r.cwe})" for r in REGRAS.values()]
if modo == "Geral":
    st.info("Revisão geral: regras disponíveis " + ", ".join(disponiveis))
    regras = None
else:
    escolha = st.multiselect("Regras", list(REGRAS), default=list(REGRAS))
    regras = escolha or None

if st.button("Executar scanner", type="primary", disabled=not codigo):
    with tempfile.TemporaryDirectory() as tmp:
        arq = Path(tmp) / Path(nome).name
        arq.write_text(codigo, encoding="utf-8")
        st.session_state["rel"] = analisar_pasta(arq, regras)
    st.session_state.pop("interp", None)

rel = st.session_state.get("rel")
if rel:
    c = rel.cobertura
    st.subheader("Relatório técnico")
    st.write(f"Regras executadas: {', '.join(rel.versoes_regras)} · "
             f"concluído {c.concluido} · parcial {c.parcial} · erro de parsing {c.erro_parsing} · "
             f"não suportado {c.nao_suportado}")
    for a in rel.arquivos:
        if a.estado != "concluido":
            st.warning(f"Estado: {a.estado}" + (f" — {a.erro}" if a.erro else ""))
        for lim in a.limitacoes:
            st.caption(f"Limitação (linha {lim.linha}): {lim.motivo}")
    n = sum(len(a.achados) for a in rel.arquivos)
    if not n:
        st.success("Nenhum achado.") if c.concluido == c.total else st.info(
            "Nenhum achado, mas a análise é parcial: isso não indica código seguro.")
    for a in (x for arq in rel.arquivos for x in arq.achados):
        st.error(f"{a.id} · {a.regra} (CWE {a.cwe}) · linhas {a.linhas}")
        st.write(f"Fonte: `{a.fonte}`  \nDestino: `{a.destino}`")
        st.write("Percurso: " + " → ".join(a.percurso))

    # --- IA ---
    st.subheader("Explicação por IA")
    if st.button("Pedir explicação", disabled=not n):
        try:
            cliente, modelo = cliente_gemini()
            with st.spinner("Consultando a IA..."):
                st.session_state["interp"] = interpretar(rel, cliente, modelo)
        except Exception as e:  # modo sem API: o relatório continua disponível
            st.warning(f"IA indisponível ({e}). O relatório técnico continua válido.")
    interp = st.session_state.get("interp")
    if interp:
        if interp.status == "falha":
            st.warning(f"IA indisponível: {interp.erro}. O relatório técnico continua válido.")
        for ex in interp.explicacoes:
            st.info(f"**{ex.id_achado}** — {ex.explicacao}" +
                    (f"\n\nCorreção sugerida: {ex.correcao_sugerida}" if ex.correcao_sugerida else ""))
        for m in interp.rejeitadas:
            st.caption(f"Rejeitado/pendente: {m}")

    # --- exportar ---
    st.subheader("Exportar")
    with tempfile.TemporaryDirectory() as tmp:
        exportar_csv(rel, Path(tmp) / "r.csv")
        csv_txt = (Path(tmp) / "r.csv").read_text(encoding="utf-8")
    col1, col2, col3 = st.columns(3)
    col1.download_button("Relatório JSON", rel.model_dump_json(indent=2), "relatorio.json", "application/json")
    col2.download_button("Relatório CSV", csv_txt, "relatorio.csv", "text/csv")
    if st.session_state.get("interp"):
        col3.download_button("Explicação JSON", st.session_state["interp"].model_dump_json(indent=2),
                             "explicacao.json", "application/json")
