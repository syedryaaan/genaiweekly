import os

import pytest
from fastapi.testclient import TestClient

from app import config as c
from app.core import generator
from app.core.rag_pipeline import answer
from app.main import app
from app.questions import QUESTIONS


def test_api():
    with TestClient(app) as api:
        assert api.get("/health").json() == {"status": "ok"}
        assert api.get("/stats").json()["pages"] == 50
        assert api.post("/ingest", json={}).json()["reused"]
        assert api.get("/assessment").json() == QUESTIONS
        assert api.post("/ask", json={"question": " "}).status_code == 422
        assert api.post("/ask", json={"question": QUESTIONS[1]}).status_code == 503
        assert (
            api.post("/ask", json={"question": QUESTIONS[2]}).json()["answer"]
            == "[not found]"
        )
        results = api.post("/assessment/run").json()
        assert len(results) == 5
        assert [bool(r["error"]) for r in results] == [True, True, False, True, False]


def test_mock_all(monkeypatch):
    monkeypatch.setattr(
        generator,
        "generate",
        lambda q, r: r[0]["text"].split("Operational Compliance Note")[0].strip(),
    )
    monkeypatch.setattr(
        generator,
        "verify",
        lambda q, r, a: {"supported": True, "sources": [r[0]["chunk_id"]]},
    )
    results = [answer(q) for q in QUESTIONS]
    assert [r["sources"] for r in results] == [
        ["page_007_chunk_002"],
        ["page_024_chunk_001"],
        [],
        ["page_038_chunk_001"],
        [],
    ]


@pytest.mark.skipif(
    not c.key() or os.getenv("RUN_LIVE") != "1", reason="Opt-in Gemini key required"
)
def test_live(monkeypatch):
    monkeypatch.setenv("ANSWER_MODE", "gemini")
    generator.client.cache_clear()
    for q, n in zip(QUESTIONS, [7, 24, None, 38, None]):
        r = answer(q)
        if n:
            assert any(s.startswith(f"page_{n:03}_") for s in r["sources"])
        else:
            assert r == {"answer": "[not found]", "sources": []}
