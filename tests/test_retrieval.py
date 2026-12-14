import numpy as np

from app import config as c
from app.core.retriever import retrieve
from app.database import chroma_store as db
from app.embeddings.embedding_model import encode
from app.ingestion.ingest import ingest
from app.questions import QUESTIONS


def test_embedding():
    v = np.array(encode(["leave", "leave"]))
    assert (
        v.shape == (2, 384)
        and np.allclose(v[0], v[1])
        and np.allclose(np.linalg.norm(v, axis=1), 1)
    )


def test_persist(monkeypatch):
    first = db.stats()
    db.client.cache_clear()
    monkeypatch.setattr("app.ingestion.ingest.encode", lambda _: 1 / 0)
    again = ingest()
    assert again["reused"] and again["indexed_at"] == first["indexed_at"]
    assert again["chunks"] == first["chunks"]
    monkeypatch.setattr(c, "SIZE", 900)
    assert not db.stats()["ready"]


def test_hits():
    for q, page in zip(QUESTIONS, [1, 2, None, 3, None]):
        hits = retrieve(q)
        if page:
            assert hits and hits[0]["page_number"] == page
            assert all(h["score"] >= c.THRESHOLD for h in hits)
        else:
            assert hits == []


def test_other_topics():
    assert retrieve("When does the telescope workshop start?")[0]["page_number"] == 4
    assert retrieve("When does the orchestra rehearse?")[0]["page_number"] == 5


def test_rebuild_on_source_change(tmp_path, monkeypatch):
    monkeypatch.setattr(c, "DB", tmp_path / "db")
    path = tmp_path / c.PDF.name
    path.write_bytes(c.PDF.read_bytes())
    monkeypatch.setattr(c, "PDF", path)
    first = ingest()
    assert first["ready"] and not first["reused"]
    path.write_bytes(path.read_bytes() + b"\n")
    assert not db.stats()["ready"]
    second = ingest()
    assert second["sha256"] != first["sha256"] and not second["reused"]
    assert second["chunks"] == first["chunks"]
    db.clear()
    assert not db.stats()["ready"]
