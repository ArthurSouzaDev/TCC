"""Benchmark: resultados do scanner no OWASP Benchmark. Só lê os metricas.json e analise_erros.md já gerados."""

import streamlit as st

from src.visualizacao import RES, carregar_metricas

st.set_page_config(page_title="Benchmark: resultados", layout="wide")
st.title("Benchmark: resultados do scanner no OWASP Benchmark")
st.info("**Esta página é sobre o OWASP Benchmark**, o conjunto público de casos de teste em Java usado para avaliar o scanner no TCC. Os números abaixo medem o desempenho de cada regra em amostras do Benchmark (piloto e avaliação final), comparando os achados com o gabarito oficial. Ela **não** mostra o código que você analisa na página principal do scanner.", icon="🧪")
st.caption("Benchmark Java, commit `1fa16b8`. Precisão, recall e F1 valem **só para os casos avaliados** "
           "(concluídos); parciais e falhas entram apenas na cobertura. Benchmark sintético: os números não "
           "indicam qualidade geral do scanner.")

linhas = carregar_metricas()
if not linhas:
    st.warning("Nenhum `metricas.json` encontrado em `resultados/`.")
    st.stop()

finais = [l for l in linhas if l["fase"] == "final" and not l["descartada"]]
padrao = [l for l in finais if l["tipo"] == "padrão"]
fluxo = [l for l in finais if l["tipo"] == "fluxo"]
k1, k2, k3 = st.columns(3)
k1.metric("Regras avaliadas", len(finais))
if padrao:
    k2.metric("Cobertura das regras de padrão", f"{min(l['cobertura'] for l in padrao):.0%} a "
              f"{max(l['cobertura'] for l in padrao):.0%}")
if fluxo:
    k3.metric("Cobertura das regras de fluxo", f"{min(l['cobertura'] for l in fluxo):.0%} a "
              f"{max(l['cobertura'] for l in fluxo):.0%}")

st.subheader("Cobertura na avaliação final, por regra")
st.caption("Fração dos casos da amostra em que a análise foi concluída. Regras de fluxo ficam perto de 0% "
           "porque o motor é linear (não atravessa `if`, laços, ternários nem métodos auxiliares).")
ordenadas = sorted(finais, key=lambda l: l["cobertura"], reverse=True)
st.bar_chart({"regra": [f"{l['regra']} ({l['tipo']})" for l in ordenadas],
              "cobertura (%)": [round(l["cobertura"] * 100) for l in ordenadas]},
             x="regra", y="cobertura (%)", horizontal=True, sort=False, height=380)

st.subheader("Tabela completa")
f1, f2, f3 = st.columns([3, 2, 2])
regras = sorted({l["regra"] for l in linhas})
escolha = f1.multiselect("Regras", regras, default=regras)
fase = f2.radio("Fase", ["final", "piloto", "todas"], horizontal=True)
descartadas = f3.toggle("Incluir versões descartadas ou substituídas", value=False,
                         help="v1 de regras alteradas após o piloto e medições refeitas após correção do scanner")
filtradas = [l for l in linhas if l["regra"] in escolha and (fase == "todas" or l["fase"] == fase)
             and (descartadas or not l["descartada"])]
pct = st.column_config.NumberColumn(format="percent")
num = st.column_config.NumberColumn(format="%.2f")
st.dataframe(filtradas, hide_index=True, use_container_width=True,
             column_config={"cobertura": pct, "taxa_fp": pct, "precisao": num, "recall": num, "f1": num,
                            "descartada": st.column_config.CheckboxColumn("descartada/substituída")})
st.caption("Métricas vazias = indefinidas (nenhum caso avaliado). Ressalvas: HASH001 e CMDI001 foram ajustadas "
           "após o piloto; critérios de limitação diferem entre regras (ver `docs/limitacoes.md` e "
           "`docs/decisoes/fases_a_b.md`).")

st.subheader("Análise de erros")
pastas = [l["pasta"] for l in filtradas if (RES / l["pasta"] / "analise_erros.md").exists()]
if pastas:
    pasta = st.selectbox("Execução", pastas)
    st.markdown((RES / pasta / "analise_erros.md").read_text(encoding="utf-8"))
else:
    st.info("Nenhuma análise de erros para as execuções filtradas.")
