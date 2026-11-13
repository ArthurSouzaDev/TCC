"""Benchmark: revisão humana das explicações da IA sobre achados do OWASP Benchmark (M11).

Só apresenta e grava a avaliação; não chama a IA nem o scanner."""

from pathlib import Path

import streamlit as st

from src.visualizacao import (CRITERIOS, NIVEIS, PASTA_REVISAO, carregar_casos, completa, resumo_avaliacoes,
                              salvar_avaliacao, trecho_codigo)

st.set_page_config(page_title="Benchmark: revisão da IA", layout="wide")
st.title("Benchmark: revisão humana das explicações da IA")
st.info("**Esta página é sobre o OWASP Benchmark**, o conjunto público de casos de teste em Java usado para avaliar o scanner no TCC. Os 20 casos abaixo são achados do scanner em arquivos do Benchmark (avaliação final das regras de padrão), explicados pela IA. Aqui você avalia **a qualidade dessas explicações**. Ela **não** mostra o código que você analisa na página principal do scanner.", icon="🧪")
st.caption(f"Casos de `{PASTA_REVISAO.as_posix()}/planilha_revisao.csv`. As respostas são salvas em "
           "`avaliacao_humana.csv`, que não é apagado quando `tools/revisao_ia.py` roda de novo.")

casos = carregar_casos()
if msg := st.session_state.pop("rev_msg", None):
    st.toast(msg)
if not casos:
    st.warning("Planilha de revisão não encontrada. Gere com `python tools/revisao_ia.py --saida "
               f"{PASTA_REVISAO.as_posix()}`.")
    st.stop()

com_ia = [c for c in casos if c["status_ia"] == "ok"]
feitos = sum(completa(c["avaliacao"]) for c in com_ia)
c1, c2, c3 = st.columns(3)
c1.metric("Achados na planilha", len(casos))
c2.metric("Com explicação da IA", len(com_ia))
c3.metric("Avaliados (4 critérios)", f"{feitos} de {len(com_ia)}")
st.progress(feitos / len(com_ia) if com_ia else 0.0)

so_pendentes = st.toggle("Mostrar só os que faltam avaliar", value=False)
lista = [c for c in casos if not (so_pendentes and completa(c["avaliacao"]))]
if not lista:
    st.success("Todos os achados com explicação foram avaliados.")
    st.stop()


def rotulo(c):
    marca = "✅" if completa(c["avaliacao"]) else ("⚠️ sem IA" if c["status_ia"] != "ok" else "⬜")
    return f"{marca} {c['caso']} · {c['regra']} · {c['id_achado']}"


if "rev_i" not in st.session_state:
    st.session_state.rev_i = 0
st.session_state.rev_i = min(st.session_state.rev_i, len(lista) - 1)
nav1, nav2, nav3 = st.columns([1, 6, 1])
if nav1.button("◀ Anterior", disabled=st.session_state.rev_i == 0):
    st.session_state.rev_i -= 1
if nav3.button("Próximo ▶", disabled=st.session_state.rev_i >= len(lista) - 1):
    st.session_state.rev_i += 1
st.session_state.rev_i = nav2.selectbox("Caso", range(len(lista)), index=st.session_state.rev_i,
                                        format_func=lambda i: rotulo(lista[i]), label_visibility="collapsed")
c = lista[st.session_state.rev_i]
linhas = [int(x) for x in c["linhas"].split()]

esq, dir_ = st.columns(2)
with esq:
    st.subheader("Código analisado")
    arq = Path(c["arquivo_para_conferir"])
    trecho = trecho_codigo(arq, linhas)
    if trecho is None:
        st.warning(f"Arquivo não encontrado: `{arq.as_posix()}`. Clone o Benchmark em `dados/benchmark/` "
                   "(ver README).")
    else:
        st.caption(f"`{arq.name}` · ► marca as linhas do achado ({c['linhas']})")
        st.code(trecho, language="java")
        with st.expander("Arquivo completo"):
            st.code(arq.read_text(encoding="utf-8", errors="replace"), language="java", line_numbers=True)
with dir_:
    st.subheader("Achado do scanner")
    st.error(f"**{c['id_achado']} · {c['regra']}** · linhas {c['linhas']}")
    st.write(f"Evidência: `{c['evidencia']}`")
    st.write(f"Motivo: {c['motivo_scanner']}")
    st.subheader("Explicação da IA")
    if c["status_ia"] != "ok":
        st.warning("A IA não gerou explicação para este caso (falha na chamada). Rode `tools/revisao_ia.py` "
                   "de novo em outro dia; não há o que avaliar por enquanto.")
    else:
        st.info(c["explicacao_ia"] + (f"\n\n**Correção sugerida:** {c['correcao_sugerida_ia']}"
                                      if c["correcao_sugerida_ia"] else ""))
        st.caption(f"Verificação automática (não substitui a revisão): IDs válidos = "
                   f"{c['verif_auto_ids_validos']}; linhas citadas existem no achado = "
                   f"{c['verif_auto_linhas_citadas_existem']}")

if c["status_ia"] == "ok":
    st.subheader("Sua avaliação")
    nomes = {"fidelidade": "Fidelidade ao relatório", "correcao_tecnica": "Correção técnica",
             "informacoes_inventadas": "Sem informações inventadas", "clareza": "Clareza"}
    a = c["avaliacao"]
    with st.form(f"form_{c['caso']}_{c['id_achado']}"):
        cols = st.columns(4)
        valores = {}
        for col, crit in zip(cols, CRITERIOS):
            valores[crit] = col.radio(nomes[crit], NIVEIS, index=NIVEIS.index(a[crit]) if a[crit] in NIVEIS else None,
                                      key=f"{crit}_{c['caso']}_{c['id_achado']}")
        valores["justificativa"] = st.text_area("Justificativa", a["justificativa"])
        valores["revisor"] = st.text_input("Revisor", a["revisor"] or st.session_state.get("revisor", ""))
        if st.form_submit_button("Salvar avaliação", type="primary"):
            valores = {k: v or "" for k, v in valores.items()}
            salvar_avaliacao(PASTA_REVISAO, c["caso"], c["id_achado"], valores)
            st.session_state["revisor"] = valores["revisor"]
            st.session_state["rev_msg"] = ("Avaliação salva." if completa(valores) else
                                           "Salvo, mas incompleto: escolha um nível nos 4 critérios.")
            st.rerun()

with st.expander("Resumo das avaliações"):
    st.caption("Só achados com explicação da IA e os 4 critérios preenchidos.")
    st.dataframe([{"critério": k, **v} for k, v in resumo_avaliacoes(casos).items()], hide_index=True)
