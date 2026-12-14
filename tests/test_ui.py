import httpx
from fastapi.testclient import TestClient
from streamlit.testing.v1 import AppTest

from app.main import app


def test_views(monkeypatch):
    with TestClient(app) as api:

        def local(method, url, **kwargs):
            return api.request(method, url.split("8000")[1], json=kwargs["json"])

        monkeypatch.setattr(httpx, "request", local)
        view = AppTest.from_file(
            "../frontend/streamlit_app.py", default_timeout=45
        ).run()
        assert not view.exception and view.metric[0].value == "5"
        for name in [
            "Knowledge Base",
            "API Configuration",
            "Assessment",
            "Ask a Question",
        ]:
            view.radio[0].set_value(name).run()
            assert not view.exception
            if name == "Assessment":
                view.button[0].click().run()
                assert len(view.session_state.results) == 5
        view.chat_input[0].set_value("When does the telescope workshop start?").run()
        assert view.expander and "Page 4" in view.expander[0].label
