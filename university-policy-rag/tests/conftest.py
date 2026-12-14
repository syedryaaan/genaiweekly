import pytest

from app import config as c
from app.core import generator
from app.ingestion.ingest import ingest


@pytest.fixture(scope="session", autouse=True)
def isolated(tmp_path_factory):
    original = c.DB
    c.DB = tmp_path_factory.mktemp("index")
    ingest()
    yield
    c.DB = original


@pytest.fixture(autouse=True)
def offline(monkeypatch, request):
    if request.node.name != "test_live":
        monkeypatch.delenv("GEMINI_API_KEY", raising=False)
        monkeypatch.setenv("ANSWER_MODE", "gemini")
        generator.client.cache_clear()
