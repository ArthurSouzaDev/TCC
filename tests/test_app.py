from streamlit.testing.v1 import AppTest


def _botao(at, rotulo):
    return next(b for b in at.button if b.label == rotulo)


def test_app_roda_scanner_sem_ia():
    at = AppTest.from_file("../app.py", default_timeout=30).run()
    assert not at.exception
    _botao(at, "Executar scanner").click().run()  # primeiro exemplo: 01_concatenado
    assert not at.exception
    assert any("F-0001" in m.value for m in at.markdown)
    assert at.metric[1].value == "1"  # achados
    assert at.json  # aba JSON


def test_atalhos_de_regras_e_revisao_dedicada():
    at = AppTest.from_file("../app.py", default_timeout=30).run()
    _botao(at, "Só padrão").click().run()
    assert any("Revisão dedicada:** 4 de 11" in c.value for c in at.caption)
    _botao(at, "Executar scanner").click().run()  # 01_concatenado é SQLi: regras de padrão não acham nada
    assert at.metric[1].value == "0"
    _botao(at, "Nenhuma").click().run()
    assert _botao(at, "Executar scanner").disabled
