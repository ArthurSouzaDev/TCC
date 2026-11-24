"""Leitor de achados: abre um achados.csv (execução salva ou enviado) e guia a triagem, um achado por vez, com a
correção da IA ao lado do código. Só lê e grava a planilha; não roda scanner nem IA."""

import pandas as pd
import streamlit as st

from src.leitor_achados import (AJUDA_SITUACAO, SITUACOES, CsvInvalido, aplicar_edicoes, data_legivel, filtrar,
                                gravar, ler, para_bytes, selo, triado)
from src.relatorio import listar_execucoes

st.set_page_config(page_title="Leitor de achados", page_icon="🔎", layout="wide")
st.title("🔎 Leitor de achados")
st.caption("Revise os problemas encontrados pelo scanner, um de cada vez: veja o código, a correção sugerida e "
           "marque o que fazer com cada um.")

# --- 1. abrir a planilha ---
salvas = [s for s in listar_execucoes() if (s["caminho"].parent / "achados.csv").exists()]
with st.container(border=True):
    st.markdown("**1. Qual análise você quer revisar?**")
    origem = st.radio("Origem", ["Análises salvas", "Enviar um achados.csv"], horizontal=True,
                      label_visibility="collapsed", index=0 if salvas else 1)
    caminho = enviado = None
    if origem == "Análises salvas":
        if not salvas:
            st.info("Ainda não há análises salvas. Elas são salvas sozinhas quando você pede a explicação da IA na "
                    "página principal.")
            st.stop()
        escolhida = st.selectbox(
            "Análise", salvas, label_visibility="collapsed",
            format_func=lambda s: f"{data_legivel(s['iniciado_em'])} · {s['entrada']} · {s['achados']} achado(s)" +
                                  (" · com IA" if s["modelo"] else ""))
        caminho = escolhida["caminho"].parent / "achados.csv"
        nome, dados, marca = data_legivel(escolhida["iniciado_em"]), caminho.read_bytes(), ("disco", str(caminho))
    else:
        enviado = st.file_uploader("Planilha baixada pelo botão \"Só achados, para triagem (CSV)\" da página "
                                   "principal", type=["csv"])
        if enviado is None:
            if not salvas:
                st.info("Ainda não há análises salvas nesta máquina. Envie um `achados.csv` ou, na página principal, "
                        "rode o scanner e peça a explicação da IA: a análise é salva sozinha e aparece aqui.")
            st.stop()
        nome, dados, marca = enviado.name, enviado.getvalue(), ("up", enviado.name, enviado.size)

if st.session_state.get("leitor_marca") != marca:  # carrega uma vez por arquivo; a triagem fica na sessão
    try:
        st.session_state["leitor_linhas"] = ler(dados)
    except CsvInvalido as e:
        st.error(f"{nome}: {e}")
        st.stop()
    st.session_state["leitor_marca"] = marca
    st.session_state["leitor_i"] = 0
linhas: list[dict] = st.session_state["leitor_linhas"]
if not linhas:
    st.success("Nenhum problema encontrado nesta análise. Lembre que análise parcial não garante código seguro.")
    st.stop()

# --- visão geral ---
feitos = sum(triado(l) for l in linhas)
m1, m2, m3, m4 = st.columns(4)
m1.metric("Problemas encontrados", len(linhas))
m2.metric("Já revisados", f"{feitos} de {len(linhas)}")
m3.metric("Com correção da IA", sum(bool(l.get("Código corrigido pela IA (não verificado)")) for l in linhas))
m4.metric("Arquivos afetados", len({l["Arquivo"] for l in linhas}))
st.progress(feitos / len(linhas), text="Triagem concluída 🎉" if feitos == len(linhas) else
            f"Faltam {len(linhas) - feitos} para revisar")

# --- 2. filtros ---
with st.container(border=True):
    st.markdown("**2. Quais problemas mostrar?**")
    f1, f2, f3, f4 = st.columns([2, 2, 2, 2])
    vulns = f1.multiselect("Tipo de problema", sorted({l["Vulnerabilidade"] for l in linhas}),
                           placeholder="Todos")
    arqs = f2.multiselect("Arquivo", sorted({l["Arquivo"] for l in linhas}), placeholder="Todos")
    sits = f3.multiselect("Situação", SITUACOES, format_func=selo, placeholder="Todas")
    busca = f4.text_input("Buscar", placeholder="ex.: nome do método, trecho do código")
    so_pendentes = st.toggle("Mostrar só os que faltam revisar", value=False)
vis = [l for l in filtrar(linhas, vulns, arqs, sits, busca) if not (so_pendentes and triado(l))]
if not vis:
    st.info("Nenhum problema com esses filtros." if not so_pendentes else "Tudo revisado nesses filtros. 🎉")
    st.stop()


def salvar(id_achado: str, valores: dict) -> None:
    st.session_state["leitor_linhas"] = novas = aplicar_edicoes(st.session_state["leitor_linhas"],
                                                                {id_achado: valores})
    if caminho is not None:
        gravar(novas, caminho)
        st.toast("Triagem salva ✅")
    else:
        st.toast("Triagem registrada. Baixe a planilha para guardar.")


st.markdown(f"**3. Revisar** · {len(vis)} de {len(linhas)} problema(s)")
aba_um, aba_tab, aba_graf = st.tabs(["🧾 Um a um", "📋 Lista completa", "📊 Resumo em gráficos"])

with aba_um:
    i = min(st.session_state.get("leitor_i", 0), len(vis) - 1)
    n1, n2, n3 = st.columns([1, 6, 1])
    if n1.button("◀ Anterior", disabled=i == 0, use_container_width=True):
        i -= 1
    if n3.button("Próximo ▶", disabled=i >= len(vis) - 1, use_container_width=True):
        i += 1
    i = n2.selectbox("Problema", range(len(vis)), index=i, label_visibility="collapsed",
                     format_func=lambda k: f"{k + 1}/{len(vis)} · {selo(vis[k].get('Situação', ''))} · "
                                           f"{vis[k]['ID']} · {vis[k]['Vulnerabilidade']} · {vis[k]['Arquivo']} "
                                           f"(linha {vis[k]['Linha']})")
    st.session_state["leitor_i"] = i
    d = vis[i]

    with st.container(border=True):
        st.markdown(f"### {d['Vulnerabilidade']}")
        st.caption(f"{selo(d.get('Situação', ''))} · {d['ID']} · 📄 `{d['Arquivo']}` · linha {d['Linha']}" +
                   (f" · método `{d['Método']}`" if d.get("Método") else ""))
        if d.get("Por que foi sinalizado"):
            st.markdown(f"**O que foi encontrado:** {d['Por que foi sinalizado']}")
        if d.get("O que significa"):
            st.markdown(f"**Por que é um risco:** {d['O que significa']}")

        antes, depois = st.columns(2)
        with antes:
            st.markdown(f"**Código atual** (linha {d['Linha']})")
            st.code(d.get("Código na linha") or "(código indisponível)", language="java")
        with depois:
            corrigido = d.get("Código corrigido pela IA (não verificado)", "")
            if corrigido:
                intervalo, _, codigo = corrigido.partition("\n")
                if not intervalo.startswith("[substitui"):
                    intervalo, codigo = "", corrigido
                st.markdown("**Correção sugerida pela IA** " +
                            (f"({intervalo.strip('[]')})" if intervalo else ""))
                st.code(codigo, language="java")
                if d.get("Imports necessários (IA)"):
                    st.caption("Acrescente no topo do arquivo: " + " ".join(
                        f"`import {i.strip()};`" for i in d["Imports necessários (IA)"].split(",")))
                st.caption("⚠️ Sugestão **não verificada**: não foi compilada nem testada. Revise antes de usar.")
            else:
                st.markdown("**Como corrigir**")
                st.success(d.get("Como corrigir") or "Sem orientação para este tipo de problema.")
        if d.get("Explicação da IA"):
            st.info(f"🤖 **Explicação da IA:** {d['Explicação da IA']}" +
                    (f"\n\n**Em resumo:** {d['Correção sugerida pela IA']}" if d.get("Correção sugerida pela IA")
                     else ""))
        if corrigido and d.get("Como corrigir"):
            st.markdown(f"**Orientação geral para corrigir:** {d['Como corrigir']}")

        with st.expander("Detalhes técnicos"):
            tecnicos = [("Regra", "Regra"), ("CWE", "CWE"), ("Categoria OWASP Top 10", "Categoria OWASP Top 10"),
                        ("Linhas envolvidas", "Todas as linhas"), ("De onde vem o dado", "Fonte"),
                        ("Onde é usado", "Destino"), ("Caminho do dado", "Caminho do dado"),
                        ("Evidência", "Evidência"), ("Referência", "Referência")]
            st.markdown("\n".join(f"- **{rot}:** {d[c]}" for rot, c in tecnicos if d.get(c)))

    with st.form(f"triagem_{d['ID']}", border=True):
        st.markdown("**Sua decisão sobre este problema**")
        opcoes = SITUACOES + [d["Situação"]] if d.get("Situação") and d["Situação"] not in SITUACOES else SITUACOES
        sit = st.radio("Situação", opcoes, horizontal=True, index=opcoes.index(d.get("Situação") or SITUACOES[0]),
                       format_func=selo, captions=[AJUDA_SITUACAO.get(o, "") for o in opcoes])
        r1, r2 = st.columns([1, 2])
        resp = r1.text_input("Responsável", d.get("Responsável", ""), placeholder="quem vai cuidar")
        obs = r2.text_input("Observações", d.get("Observações", ""), placeholder="ex.: corrigido no commit abc123")
        b1, b2, _ = st.columns([1, 1, 3])
        so_salvar = b1.form_submit_button("Salvar", use_container_width=True)
        e_proximo = b2.form_submit_button("Salvar e ir para o próximo ▶", type="primary", use_container_width=True,
                                          disabled=i >= len(vis) - 1 and not so_salvar)
        if so_salvar or e_proximo:
            salvar(d["ID"], {"Situação": sit, "Responsável": resp, "Observações": obs})
            if e_proximo and i < len(vis) - 1 and not so_pendentes:  # só pendentes: o próximo já sobe para i
                st.session_state["leitor_i"] = i + 1
            st.rerun()

with aba_tab:
    st.dataframe(pd.DataFrame([{
        "Situação": selo(l.get("Situação", "")), "ID": l["ID"], "Problema": l["Vulnerabilidade"],
        "Arquivo": l["Arquivo"], "Linha": l["Linha"], "Código": l.get("Código na linha", ""),
        "Correção da IA": "✔" if l.get("Código corrigido pela IA (não verificado)") else "",
        "Responsável": l.get("Responsável", ""), "Observações": l.get("Observações", "")} for l in vis]),
        hide_index=True, use_container_width=True,
        column_config={"Código": st.column_config.TextColumn(width="large")})
    st.caption("Para registrar a decisão de cada problema, use a aba **Um a um**.")

def contagem(valores: list[str]) -> pd.DataFrame:
    return pd.Series(valores).value_counts().rename_axis("item").reset_index(name="quantidade")


with aba_graf:
    for col, titulo, valores in zip(st.columns(2), ["Problemas por tipo", "Problemas por situação"],
                                    [[l["Vulnerabilidade"] for l in vis], [selo(l.get("Situação", "")) for l in vis]]):
        with col:
            st.markdown(f"**{titulo}**")
            st.bar_chart(contagem(valores), x="item", y="quantidade", horizontal=True, sort=False,
                         x_label="", y_label="quantidade", height=60 + 40 * len(set(valores)))

# --- guardar ---
st.divider()
s1, s2 = st.columns([1, 3])
s1.download_button("⬇️ Baixar planilha com a triagem", para_bytes(st.session_state["leitor_linhas"]),
                   "achados.csv", "text/csv", use_container_width=True)
s2.caption(f"Cada decisão é salva na hora em `{caminho.as_posix()}`. O relatório técnico (JSON) não muda."
           if caminho is not None else
           "⚠️ Planilha enviada: as decisões ficam só nesta sessão. **Baixe a planilha** para não perdê-las.")
