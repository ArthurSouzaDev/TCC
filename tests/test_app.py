from streamlit.testing.v1 import AppTest


def _botao(at, inicio):
    return next(b for b in at.button if b.label.startswith(inicio))


def _metrica(at, rotulo):
    return next(m.value for m in at.metric if m.label == rotulo)


def test_app_roda_scanner_sem_ia():
    at = AppTest.from_file("../app.py", default_timeout=30).run()
    assert not at.exception
    _botao(at, "Executar scanner").click().run()  # exemplo padrão: 01_concatenado
    assert not at.exception
    assert any("F-0001" in m.value for m in at.markdown)
    assert _metrica(at, "Achados") == "1" and _metrica(at, "Arquivos") == "1"
    assert at.json  # aba JSON


def test_ia_desligada_esconde_o_botao(monkeypatch):
    """LLM_PROVIDER=nenhum (issue #45): sem botão de IA, com aviso; o relatório continua completo."""
    monkeypatch.setenv("LLM_PROVIDER", "nenhum")
    at = AppTest.from_file("../app.py", default_timeout=30).run()
    _botao(at, "Executar scanner").click().run()
    assert not at.exception
    assert _metrica(at, "Achados") == "1"
    assert not any(b.label.startswith("Pedir explicação") for b in at.button)
    assert any("IA desligada" in c.value for c in at.caption)


def test_f5_nao_gasta_outra_requisicao(monkeypatch, tmp_path):
    """#55: depois de recarregar a página (nova sessão), o mesmo código reaproveita a resposta do cache."""
    import json

    from src import llm

    chamadas = []

    class Falso:
        nome, modelo = "falso", "falso-1"

        def gerar_json(self, prompt, schema=None):
            chamadas.append(1)
            return json.dumps({"explicacoes": [{"id_achado": "F-0001", "explicacao": "Explicação guardada."}]})

    monkeypatch.setitem(llm.PROVEDORES, "falso", Falso)
    monkeypatch.setenv("LLM_PROVIDER", "falso")
    monkeypatch.setenv("LLM_CACHE_DIR", str(tmp_path))
    monkeypatch.setenv("EXECUCOES_DIR", str(tmp_path / "execucoes"))
    monkeypatch.setenv("GEMINI_MODEL_RESERVA", "")  # independe do .env da máquina
    for sessao in range(2):  # a segunda sessão simula o F5
        at = AppTest.from_file("../app.py", default_timeout=30).run()
        _botao(at, "Executar scanner").click().run()
        _botao(at, "Pedir explicação").click().run()
        assert not at.exception
        assert any("Explicação guardada." in i.value for i in at.info)
    assert len(chamadas) == 1
    assert any("cache local" in c.value for c in at.caption)


def test_codigo_corrigido_pela_ia_aparece_como_diff(monkeypatch, tmp_path):
    """Prompt v2 (#46) com um provedor falso: o cartão mostra a explicação e o diff da correção."""
    import json

    from src import llm

    monkeypatch.setenv("LLM_CACHE_DIR", str(tmp_path))
    monkeypatch.setenv("EXECUCOES_DIR", str(tmp_path / "execucoes"))
    monkeypatch.setenv("GEMINI_MODEL_RESERVA", "")  # independe do .env da máquina

    class Falso:
        nome, modelo = "falso", "falso-1"

        def gerar_json(self, prompt, schema=None):
            assert "TRECHO (linhas 2 a 11)" in prompt  # o código veio da memória da interface
            return json.dumps({"explicacoes": [{
                "id_achado": "F-0001", "explicacao": "Concatena o id na consulta.",
                "correcao_sugerida": "Usar PreparedStatement.", "linha_inicio": 8, "linha_fim": 9,
                "codigo_corrigido": '        PreparedStatement ps = conn.prepareStatement("SELECT * FROM users WHERE id = ?");'}]})

    monkeypatch.setitem(llm.PROVEDORES, "falso", Falso)
    monkeypatch.setenv("LLM_PROVIDER", "falso")
    at = AppTest.from_file("../app.py", default_timeout=30).run()
    _botao(at, "Executar scanner").click().run()
    _botao(at, "Pedir explicação").click().run()
    assert not at.exception
    assert any("Concatena o id" in i.value for i in at.info)
    diffs = [c.value for c in at.code if c.language == "diff"]
    assert diffs and "+        PreparedStatement ps" in diffs[0] and '-        stmt.executeQuery(sql);' in diffs[0]
    assert any("não verificada" in m.value for m in at.markdown)

    # gravação automática (18/11): a execução fica salva com o código e reabre, em outra sessão, com o mesmo diff
    salvos = list((tmp_path / "execucoes").glob("*/relatorio.json"))
    assert len(salvos) == 1 and (salvos[0].parent / "achados.csv").exists()
    assert any("Salvo automaticamente" in c.value for c in at.caption)
    at = AppTest.from_file("../app.py", default_timeout=30).run()
    at.radio[0].set_value("Abrir relatório salvo").run()
    next(s for s in at.selectbox if s.label.startswith("Execuções salvas")).select_index(0).run()
    assert not at.exception
    assert any("código-fonte incluído" in c.value for c in at.caption)
    diffs2 = [c.value for c in at.code if c.language == "diff"]
    assert diffs2 == diffs


def test_atalhos_de_regras_e_revisao_dedicada():
    at = AppTest.from_file("../app.py", default_timeout=30).run()
    _botao(at, "Só padrão").click().run()
    assert any("Revisão dedicada:** 4 de 11" in c.value for c in at.caption)
    _botao(at, "Executar scanner").click().run()  # 01_concatenado é SQLi: regras de padrão não acham nada
    assert _metrica(at, "Achados") == "0"
    _botao(at, "Nenhuma").click().run()
    assert _botao(at, "Executar scanner").disabled


def test_varios_exemplos_numa_execucao_com_filtro_por_arquivo():
    at = AppTest.from_file("../app.py", default_timeout=30).run()
    ms = at.multiselect[0]
    alvo = [o for o in ms.options if o.startswith(("01_concatenado", "hash001/01_md5", "cmdi001/01"))]
    assert len(alvo) == 3
    for o in alvo[1:]:
        ms.select(o)
    at.run()
    _botao(at, "Executar scanner em 3 arquivos").click().run()
    assert not at.exception
    assert _metrica(at, "Arquivos") == "3" and _metrica(at, "Achados") == "3"
    sel = next(s for s in at.selectbox if s.label == "Mostrar")
    sel.select_index(1).run()  # um arquivo só
    assert not at.exception
    assert any(t.label.startswith("Achados (1)") for t in at.tabs)


def test_origem_abrir_relatorio_salvo_abre_sem_erro():
    """#55: a opção existe e, sem arquivo enviado, não executa nada (o envio é testado em test_salvar_ia.py)."""
    at = AppTest.from_file("../app.py", default_timeout=30).run()
    at.radio[0].set_value("Abrir relatório salvo").run()
    assert not at.exception
    assert _botao(at, "Executar scanner").disabled
