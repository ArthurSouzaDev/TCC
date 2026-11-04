from streamlit.testing.v1 import AppTest


def test_app_roda_scanner_sem_ia():
    at = AppTest.from_file("../app.py", default_timeout=30).run()
    assert not at.exception
    at.button[0].click().run()  # Executar scanner (primeiro exemplo: concatenado)
    assert not at.exception
    assert any("F-0001" in e.value for e in at.error)
