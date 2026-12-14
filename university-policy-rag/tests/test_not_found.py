import pytest

from app.core import generator
from app.core.rag_pipeline import answer
from app.questions import QUESTIONS

missing = {"answer": "[not found]", "sources": []}


@pytest.mark.parametrize("q", [QUESTIONS[2], QUESTIONS[4]])
def test_abstain(q):
    assert answer(q) == missing


@pytest.mark.parametrize(
    "candidate,ids,supported",
    [
        ("", [], True),
        ("98% is required.", ["page_007_chunk_002"], True),
        ("You are eligible.", ["page_007_chunk_002"], False),
        ("4 marks.", ["page_999_chunk_001"], True),
        ("The deadline is 4 days.", ["page_007_chunk_002"], True),
    ],
)
def test_reject(monkeypatch, candidate, ids, supported):
    monkeypatch.setattr(generator, "generate", lambda *args: candidate)
    monkeypatch.setattr(
        generator, "verify", lambda *args: {"supported": supported, "sources": ids}
    )
    assert answer(QUESTIONS[0]) == missing


def test_numbers_must_be_on_cited_chunk(monkeypatch):
    monkeypatch.setattr(generator, "generate", lambda *args: "10 marks")
    monkeypatch.setattr(
        generator,
        "verify",
        lambda *args: {"supported": True, "sources": ["page_007_chunk_002"]},
    )
    assert answer(QUESTIONS[0]) == missing
