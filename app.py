"""Interface Streamlit. Só apresenta: chama scanner e interpretador; sem lógica de detecção."""

import tempfile
from collections import Counter
from pathlib import Path

import streamlit as st

from src.cache_ia import com_cache
from src.config import carregar_env
from src.correcao import aplicar, com_imports, diff
from src.entrada import EntradaInvalida, abrir_relatorio_salvo, adicionar, analisar_textos, ler_zip
from src.leitor_achados import data_legivel
from src.interpretador_ia import cliente_do_provedor, cliente_reserva, interpretar, mensagem_para_pessoa
from src.llm import ia_desligada
from src.regras import REGRAS
from src.relatorio import (com_ia, exportar_csv, exportar_csv_achados, linhas_achados, linhas_arquivos,
                           listar_execucoes, salvar_execucao)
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
origem = st.radio("Origem", ["Exemplos", "Colar código", "Enviar arquivos", "Abrir relatório salvo"], horizontal=True,
                  label_visibility="collapsed")
arquivos: dict[str, str] = {}  # nome relativo -> código


def nome_ex(p):
    return p.relative_to("exemplos_dev").as_posix()


if origem == "Exemplos" and exemplos:
    for ex in st.multiselect("Exemplos (escolha um ou vários)", exemplos, default=exemplos[:1], format_func=nome_ex):
        adicionar(arquivos, nome_ex(ex), ex.read_text(encoding="utf-8"))
elif origem == "Colar código":
    codigo = st.text_area("Código Java", height=250)
    if codigo:
        arquivos["entrada.java"] = codigo
elif origem == "Enviar arquivos":
    enviados = st.file_uploader("Arquivos .java (um ou vários) ou um .zip com o projeto", type=["java", "zip"],
                                accept_multiple_files=True,
                                help="Do .zip só os arquivos .java são lidos, mantendo as pastas. "
                                     "Todos os arquivos são analisados numa execução só.")
    for up in enviados or []:
        if up.name.lower().endswith(".zip"):
            try:
                for nome, texto in ler_zip(up.getvalue()).items():
                    adicionar(arquivos, f"{Path(up.name).stem}/{nome}", texto)
            except EntradaInvalida as e:
                st.error(f"{up.name}: {e}")
        else:
            adicionar(arquivos, up.name, up.getvalue().decode("utf-8", "replace"))
else:  # reabrir um relatório salvo, com a explicação da IA e o código, sem nova requisição (#55)
    salvas = listar_execucoes()
    escolhida = st.selectbox(
        f"Execuções salvas automaticamente nesta máquina ({len(salvas)})", salvas, index=None,
        format_func=lambda s: f"{data_legivel(s['iniciado_em'])} · {s['entrada']} · {s['achados']} achado(s) · " +
                              (f"IA: {s['modelo']}" if s["modelo"] else "sem IA"),
        placeholder="Escolha uma execução" if salvas else "Nenhuma ainda: são salvas ao pedir a explicação da IA",
        disabled=not salvas)
    salvo = st.file_uploader("Ou envie um relatório JSON baixado nesta interface (botão \"Relatório completo "
                             "(JSON)\")", type=["json"])
    if salvo is not None:
        nome, dados, marca = salvo.name, salvo.getvalue(), (salvo.name, salvo.size)
    elif escolhida is not None:
        caminho = escolhida["caminho"]
        nome, dados, marca = caminho.parent.name, caminho.read_bytes(), (str(caminho), caminho.stat().st_mtime)
    else:
        nome = dados = marca = None
    if dados is not None:
        try:
            carregado, ia, cod = abrir_relatorio_salvo(dados)
        except EntradaInvalida as e:
            st.error(f"{nome}: {e}")
        else:
            if st.session_state.get("rel_salvo") != marca:  # carrega uma vez; não desfaz o que vier depois
                st.session_state["rel"], st.session_state["interp"] = carregado, ia
                st.session_state["rel_codigos"] = cod
                st.session_state["rel_salvo"] = marca
                st.session_state.pop("interp_pasta", None)
            st.caption(f"Relatório de {carregado.iniciado_em} · {carregado.cobertura.total} arquivo(s) · " +
                       (f"explicação da IA incluída ({ia.modelo}, {len(ia.explicacoes)} achado(s))" if ia
                        else "sem explicação da IA") +
                       (" · código-fonte incluído: o trecho e o diff da correção aparecem." if cod else
                        ". Relatório sem o código-fonte (gravado antes de 18/11/2026): o trecho e o diff não "
                        "aparecem, só o código corrigido."))
if arquivos:
    linhas_total = sum(len(c.splitlines()) for c in arquivos.values())
    st.caption(f"**{len(arquivos)} arquivo(s)** · {linhas_total} linhas no total")
    with st.expander("Ver código"):
        ver = st.selectbox("Arquivo", list(arquivos)) if len(arquivos) > 1 else next(iter(arquivos))
        st.code(arquivos[ver], language="java", line_numbers=True)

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

rotulo = "Executar scanner" if len(arquivos) <= 1 else f"Executar scanner em {len(arquivos)} arquivos"
if st.button(rotulo, type="primary", disabled=not arquivos or not selecionadas):
    with st.spinner(f"Analisando {len(arquivos)} arquivo(s)..."):
        st.session_state["rel"] = analisar_textos(arquivos, regras)
    st.session_state["rel_codigos"] = dict(arquivos)
    st.session_state.pop("interp", None)

# --- 3. resultado ---
rel = st.session_state.get("rel")
if rel:
    st.subheader("3. Resultado")
    c = rel.cobertura
    varios = len(rel.arquivos) > 1
    codigos = st.session_state.get("rel_codigos", {})
    todos_achados = [(arq.arquivo, x) for arq in rel.arquivos for x in arq.achados]
    todas_lim = [(arq.arquivo, l) for arq in rel.arquivos for l in arq.limitacoes]
    achados = [x for _, x in todos_achados]
    m1, m2, m3, m4, m5 = st.columns(5)
    m1.metric("Arquivos", c.total)
    if varios:
        m2.metric("Analisados por completo", f"{c.concluido} de {c.total}")
    else:
        m2.metric("Estado da análise", ESTADOS.get(rel.arquivos[0].estado, rel.arquivos[0].estado))
    m3.metric("Achados", len(todos_achados))
    m4.metric("Limitações", len(todas_lim))
    m5.metric("Regras executadas", len(rel.versoes_regras))
    for a in rel.arquivos:
        if a.erro:
            st.warning(f"{a.arquivo} · {ESTADOS.get(a.estado, a.estado)}: {a.erro}")
    if not achados:
        if c.concluido == c.total:
            st.success("Nenhum achado nas regras executadas.")
        else:
            st.info("Nenhum achado, mas a análise é parcial: isso não indica código seguro. Veja a aba Limitações.")

    # IA: o botão fica antes das abas para a explicação aparecer em cada achado
    interp = st.session_state.get("interp")
    if achados and ia_desligada():
        st.caption("IA desligada (`LLM_PROVIDER=nenhum`): nenhum código é enviado para fora da máquina. "
                   "O relatório técnico e as correções fixas da planilha continuam disponíveis.")
    elif achados:
        ia1, ia2 = st.columns([1, 3])
        if ia1.button("Pedir explicação à IA"):
            try:
                cliente, modelo = cliente_do_provedor()
                cliente = com_cache(cliente, modelo)  # mesmo código e modelo: reaproveita a resposta (#55)
                reserva = cliente_reserva()  # GEMINI_MODEL_RESERVA: usado só se o principal falhar
                if reserva:
                    reserva = (com_cache(reserva[0], reserva[1]), reserva[1])  # cache próprio de cada modelo
                with st.spinner("Consultando a IA (pode levar 1 a 2 minutos)..."):
                    st.session_state["interp"] = interp = interpretar(rel, cliente, modelo, codigos=codigos,
                                                                      reserva=reserva)
                usado = reserva[0] if reserva and interp.falha_modelo_principal else cliente
                st.session_state["interp_cache"] = usado.do_cache
                st.session_state.pop("interp_pasta", None)
                if interp.status != "falha":  # guarda para consultar depois, com o código-fonte
                    try:
                        st.session_state["interp_pasta"] = salvar_execucao(rel, interp, codigos)
                    except OSError as e:
                        ia2.warning(f"A explicação não pôde ser salva em disco ({e}). Baixe o JSON abaixo.")
            except Exception as e:  # modo sem API: o relatório continua disponível
                ia2.warning(f"IA indisponível ({e}). O relatório técnico continua válido.")
        if interp and interp.status == "falha":
            ia2.warning(("Os dois modelos falharam (principal e reserva). " if interp.falha_modelo_principal else "")
                        + f"{mensagem_para_pessoa(interp.erro)} O relatório técnico continua válido.")
        elif interp:
            if interp.falha_modelo_principal:
                principal, _, motivo = interp.falha_modelo_principal.partition(": ")
                ia2.info(f"O modelo principal (`{principal}`) não respondeu "
                         f"({mensagem_para_pessoa(motivo).split('(')[0].strip().rstrip('.')}). "
                         f"A resposta veio do modelo reserva, `{interp.modelo}`.")
            ia2.caption(f"Explicações de `{interp.modelo}` em cada achado, em azul. A IA não cria nem altera achados." +
                        (" Resposta reaproveitada do cache local: nenhuma requisição gasta."
                         if st.session_state.get("interp_cache") else "") +
                        (f" Salvo automaticamente em `{st.session_state['interp_pasta'].as_posix()}` (JSON com "
                         "o código-fonte e CSVs); reabra em \"Abrir relatório salvo\"."
                         if st.session_state.get("interp_pasta") else
                         " Para guardar, baixe o **Relatório completo (JSON)** abaixo: ele leva a explicação."))
    explic = {e.id_achado: e for e in interp.explicacoes} if interp else {}

    filtro = None
    if varios:
        por_arq = Counter(arq for arq, _ in todos_achados)
        estado_de = {a.arquivo: ESTADOS.get(a.estado, a.estado) for a in rel.arquivos}
        opcoes = ["Todos os arquivos"] + [a.arquivo for a in rel.arquivos]
        escolha = st.selectbox("Mostrar", opcoes, format_func=lambda o: o if o == opcoes[0] else
                               f"{o} · {por_arq.get(o, 0)} achado(s) · {estado_de[o]}")
        filtro = None if escolha == opcoes[0] else escolha
    vis_achados = [(a, x) for a, x in todos_achados if filtro in (None, a)]
    vis_lim = [(a, l) for a, l in todas_lim if filtro in (None, a)]

    aba_ach, aba_tab, aba_lim, aba_json = st.tabs(
        [f"Achados ({len(vis_achados)})", "Tabela", f"Limitações ({len(vis_lim)})", "JSON"])
    with aba_ach:
        if not vis_achados:
            st.caption("Sem achados.")
        for arq_x, x in vis_achados:
            with st.container(border=True):
                nome_regra = REGRAS[x.regra].nome if x.regra in REGRAS else x.regra
                st.markdown(f"#### {x.id} · {nome_regra}")
                st.caption((f"📄 `{arq_x}` · " if varios else "") +
                           f"{x.regra} · CWE {x.cwe} · método `{x.metodo}` · linha(s) {', '.join(map(str, x.linhas))}")
                st.markdown(f"**Por quê:** {x.motivo}")
                if x.percurso:  # regra de fluxo: mostra o caminho do dado
                    st.markdown(f"**Fonte:** `{x.fonte}`  \n**Destino:** `{x.destino}`")
                    st.markdown("**Percurso do dado:**\n" + "\n".join(f"{i}. `{p}`" for i, p in enumerate(x.percurso, 1)))
                else:
                    st.markdown(f"**Onde:** `{x.destino}`")
                if arq_x in codigos:
                    st.code(trecho_texto(codigos[arq_x], x.linhas, margem=3), language="java")
                if x.id in explic:
                    e = explic[x.id]
                    st.info(f"**Explicação da IA:** {e.explicacao}" +
                            (f"\n\n**Correção sugerida:** {e.correcao_sugerida}" if e.correcao_sugerida else ""))
                    if e.codigo_corrigido and arq_x not in codigos:  # relatório reaberto: sem o código-fonte
                        st.markdown(f"**Código corrigido sugerido pela IA** (substitui as linhas {e.linha_inicio} a "
                                    f"{e.linha_fim}; **não verificado**):")
                        st.code(e.codigo_corrigido, language="java")
                        if e.imports:
                            st.caption("Acrescente no topo do arquivo: " +
                                       " ".join(f"`import {i};`" for i in e.imports))
                    elif e.codigo_corrigido:
                        st.markdown(f"**Código corrigido sugerido pela IA** (linhas {e.linha_inicio} a "
                                    f"{e.linha_fim}). Sugestão **não verificada**: não foi compilada nem "
                                    "analisada de novo pelo scanner. Revise antes de usar.")
                        try:
                            corrigido = com_imports(aplicar(codigos[arq_x], e.linha_inicio, e.linha_fim,
                                                            e.codigo_corrigido), e.imports)
                            st.code(diff(codigos[arq_x], corrigido, arq_x), language="diff")
                        except ValueError:
                            st.code(e.codigo_corrigido, language="java")
        if interp:
            for m in interp.avisos:
                st.warning(f"Atenção na correção sugerida: {m}")
            for m in interp.rejeitadas:
                st.caption(f"Rejeitado/pendente na resposta da IA: {m}")
    with aba_tab:
        st.markdown("**Planilha de triagem** (prévia do `achados.csv`): o que corrigir, onde e como")
        st.dataframe([l for l in linhas_achados(rel, codigos, interp) if filtro in (None, l["Arquivo"])],
                     hide_index=True, use_container_width=True,
                     column_order=(["ID", "Arquivo"] if varios else ["ID"]) +
                                  ["Vulnerabilidade", "Categoria OWASP Top 10", "Linha", "Código na linha",
                                   "Como corrigir", "Situação"],
                     column_config={"Código na linha": st.column_config.TextColumn(width="large"),
                                    "Como corrigir": st.column_config.TextColumn(width="large")})
        st.caption("No arquivo baixado vêm todas as colunas: arquivo, método, linhas, evidência, fonte, destino, "
                   "caminho do dado, o que significa, referência, explicação da IA (se pedida), Responsável e Observações.")
        st.markdown("**Arquivos**: o que foi e o que não foi analisado")
        st.dataframe([l for l in linhas_arquivos(rel) if filtro in (None, l["Arquivo"])],
                     hide_index=True, use_container_width=True)
    with aba_lim:
        if not vis_lim:
            st.caption("Nenhuma limitação: tudo o que as regras precisavam foi analisado.")
        else:
            st.caption("Trechos que o scanner não conseguiu analisar. Eles podem esconder achados.")
            st.dataframe([({"arquivo": a} if varios else {}) |
                          {"linha": l.linha, "regra": l.regra or "todas", "método": l.metodo, "motivo": l.motivo}
                          for a, l in vis_lim], hide_index=True, use_container_width=True)
    with aba_json:
        st.caption("Relatório técnico completo (todos os arquivos), o mesmo enviado à IA. "
                   "Clique nas setas para abrir ou fechar.")
        st.json(rel.model_dump(), expanded=3)

    # --- exportar ---
    st.subheader("4. Exportar")
    with tempfile.TemporaryDirectory() as tmp:
        exportar_csv_achados(rel, Path(tmp) / "a.csv", codigos, interp)
        exportar_csv(rel, Path(tmp) / "r.csv", codigos, interp)
        csv_achados, csv_completo = (Path(tmp) / "a.csv").read_bytes(), (Path(tmp) / "r.csv").read_bytes()
    st.caption("Os CSVs abrem direto no Excel em português (separador `;`, acentos preservados).")
    e1, e2, e3 = st.columns(3)
    e1.download_button("Relatório completo (CSV)", csv_completo, "relatorio.csv", "text/csv", type="primary",
                       help="Tudo o que está no JSON, em seções: resumo da execução, arquivos, achados (com código, "
                            "o que significa e como corrigir), limitações e, se pedida, a explicação da IA.")
    e2.download_button("Relatório completo (JSON)", com_ia(rel, interp, codigos).model_dump_json(indent=2),
                       "relatorio.json", "application/json",
                       help="Relatório técnico, o código-fonte analisado (campo codigos_fonte) e, se pedida, a "
                            "explicação e o código corrigido da IA (campo interpretacao_ia). Pode ser reaberto em "
                            "\"Abrir relatório salvo\", sem nova requisição, com o trecho e o diff da correção.")
    e3.download_button("Só achados, para triagem (CSV)", csv_achados, "achados.csv", "text/csv",
                       help="Uma tabela simples, um achado por linha, boa para filtrar e marcar Situação/Responsável.")
