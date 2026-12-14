"""Real MiniLM, real Chroma and the assigned PDF. No calls to Gemini."""

import pytest
from fastapi.testclient import TestClient

from app import config as c
from app.assessment import run_assessment
from app.core import extractive, generator
from app.core.rag_pipeline import answer, evidence
from app.core.retriever import retrieve
from app.main import app


@pytest.fixture(autouse=True)
def local(monkeypatch):
    monkeypatch.delenv("ANSWER_MODE", raising=False)
    monkeypatch.setattr(
        generator, "generate", lambda *_: pytest.fail("Unexpected Gemini request")
    )


def test_local_assessment():
    results = run_assessment()
    assert [r["answer_mode"] for r in results] == ["local"] * 5
    assert all(r["error"] is None for r in results)
    for r, n in zip(results, [7, 24, None, 38, None]):
        if n is None:
            assert r["answer"] == "[not found]" and not r["sources"]
        else:
            assert r["sources"] and all(
                cid.startswith(f"page_{n:03}_") for cid in r["sources"]
            )
            assert set(r["sources"]) == {hit["chunk_id"] for hit in r["retrieved"]}
    assert all(
        t in results[0]["answer"]
        for t in ["4 attendance marks", "75%", "ineligible", "approved", "15%"]
    )
    assert all(
        t in results[1]["answer"]
        for t in ["Campus Manager", "7 days", "NOT be accepted", "zero relaxation"]
    )
    assert all(
        t in results[3]["answer"]
        for t in ["40%", "Faculty Coordinator", "initial review"]
    )


@pytest.mark.parametrize(
    "rate,marks",
    [
        ("0", 0),
        ("59.99", 0),
        ("60", 4),
        ("74.99", 4),
        ("75", 6),
        ("79.99", 6),
        ("80", 8),
        ("89.99", 8),
        ("90", 10),
        ("100", 10),
    ],
)
def test_attendance(rate, marks):
    r = answer(f"I have {rate}% attendance. Can I sit the final?")
    assert f"{marks} attendance marks" in r["answer"]
    assert ("ineligible" in r["answer"]) == (float(rate) < 75)
    assert all(i.startswith("page_007_") for i in r["sources"])


@pytest.mark.parametrize(
    "question",
    [
        "What is the hostel curfew?",
        "What is the monthly hostel fee?",
        "How much is the hostel deposit?",
        "What are the library opening hours?",
        "Can I book a squash court?",
        "What is the campus WiFi password?",
        "How many days are allowed for duty leave?",
        "Who is the student club president?",
        "Who approves the attendance exemption?",
        "What is the attendance award at 79.995%?",
        "What if my attendance is 120%?",
        "What is the minimum attendance? And what time does the gym open?",
    ],
)
def test_no_unsupported_answer(question):
    assert answer(question) == {"answer": "[not found]", "sources": []}
    assert not evidence.get()


@pytest.mark.parametrize(
    "question,phrase",
    [
        ("Who gets the medical certificate?", "Campus Manager"),
        ("What do I need for my hall ticket?", "No Dues Certificate"),
        ("Where are hostel visitor records archived?", "central repository"),
        ("What should I wear for an industry visit?", "formal attire"),
        ("What is the attendance weightage?", "10%"),
        ("When must I pay hostel dues?", "examination week"),
        ("How many signatures does a new club need?", "40%"),
    ],
)
def test_local_questions(question, phrase):
    r = answer(question)
    assert phrase in r["answer"]
    assert set(r["sources"]) == {hit["chunk_id"] for hit in evidence.get()}


def test_multiple_questions():
    r = answer("What is the minimum attendance? And how do I get medical leave?")
    assert {row["page_number"] for row in evidence.get()} == {7, 24}
    assert "75%" in r["answer"] and "7 days" in r["answer"]


def test_data_driven_bands():
    # Mutate a test copy of the retrieved band. No production threshold lookup table.
    rows = retrieve("Marks for 70% attendance", expand=True)
    for row in rows:
        row["text"] = row["text"].replace("74.99%: 4 marks", "74.99%: 2 marks")
    r = extractive.read("Marks for 70% attendance", rows)
    assert "2 attendance marks" in r["answer"]


def test_auto_selects_before_call_only(monkeypatch):
    monkeypatch.setenv("GEMINI_API_KEY", "test-only")
    assert c.answer_mode() == "gemini"
    monkeypatch.setenv("ANSWER_MODE", "local")
    assert "Campus Manager" in answer("How do I submit medical leave?")["answer"]


def test_api():
    with TestClient(app) as api:
        assert api.get("/stats").json()["answer_mode"] == "local"
        a = api.post("/ask", json={"question": "What are the hostel rules?"}).json()
        assert "hostel dues" in a["answer"] and "visitor logs" in a["answer"]
        assert all(i in a["sources"] for i in [r["chunk_id"] for r in a["context"]])
        assert not any(r["error"] for r in api.post("/assessment/run").json())
