import pytest

from app import config as c
from app.core import generator
from app.ingestion.ingest import ingest


@pytest.fixture(scope="session", autouse=True)
def isolated(tmp_path_factory):
    from scripts.demo import create_demo

    original, original_pdf = c.DB, c.PDF
    c.PDF = tmp_path_factory.mktemp("demo") / "demo.pdf"
    create_demo(c.PDF)
    c.DB = tmp_path_factory.mktemp("index")
    ingest()
    yield
    c.DB, c.PDF = original, original_pdf


@pytest.fixture(autouse=True)
def offline(monkeypatch, request):
    if request.node.name != "test_live":
        monkeypatch.delenv("GEMINI_API_KEY", raising=False)
        generator.client.cache_clear()
