from __future__ import annotations

from pathlib import Path

from streamlit.testing.v1 import AppTest

APP = str(Path(__file__).resolve().parents[1] / "streamlit_app.py")


def test_title_and_section_switch(use_fake):
    at = AppTest.from_file(APP, default_timeout=30).run()
    assert not at.exception
    assert at.title[0].value == "Dispatch incident management"
    assert "Incidents" in [s.value for s in at.subheader]
    at.segmented_control(key="section").set_value("Reference data").run()
    assert not at.exception
    assert "Reference data" in [s.value for s in at.subheader]


def test_flash_is_shown_once(use_fake):
    at = AppTest.from_file(APP, default_timeout=30)
    at.session_state["flash"] = "Incident created."
    at.run()
    assert at.success[0].value == "Incident created."
    at.run()
    assert len(at.success) == 0


def test_backend_down_is_an_error_not_a_crash(monkeypatch):
    monkeypatch.setenv("DISPATCH_API_URL", "http://127.0.0.1:1")
    from app import api_client

    api_client.get_client.cache_clear()
    at = AppTest.from_file(APP, default_timeout=30).run()
    api_client.get_client.cache_clear()
    assert not at.exception
    assert at.error[0].value.startswith("Cannot reach the backend")
