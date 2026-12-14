import pytest

from app.config import Failure
from app.core import generator as g
from app.core.rag_pipeline import answer
from app.questions import QUESTIONS


def test_missing_key():
    with pytest.raises(Failure, match="GEMINI_API_KEY"):
        answer(QUESTIONS[0])


def test_invalid():
    with pytest.raises(Failure):
        answer("  ")


def test_rate_limit(monkeypatch):
    class Bad:
        def __init__(self, **kwargs):
            exc = RuntimeError("secret")
            exc.code = 429
            raise exc

    monkeypatch.setenv("GEMINI_API_KEY", "test-only")
    monkeypatch.setattr(g.genai, "Client", Bad)
    with pytest.raises(Failure) as e:
        answer(QUESTIONS[0])
    assert e.value.status == 429 and "secret" not in str(e.value)


def test_mock_sdk(monkeypatch):
    from types import SimpleNamespace as Obj

    outputs = iter(
        [
            "At least 40% of the batch must support the club. The Faculty Coordinator reviews it first.",
            '{"supported":true,"sources":["page_038_chunk_001"]}',
        ]
    )
    api = Obj(
        models=Obj(
            get=lambda **kw: Obj(supported_actions=["generateContent"]),
            generate_content=lambda **kw: Obj(text=next(outputs)),
        )
    )
    monkeypatch.setenv("GEMINI_API_KEY", "test-only")
    monkeypatch.setattr(g.genai, "Client", lambda **kw: api)
    assert answer(QUESTIONS[3])["sources"] == ["page_038_chunk_001"]


def test_timeout_redaction(monkeypatch):
    class Timeout:
        def __init__(self, **kwargs):
            raise TimeoutError("private error text")

    monkeypatch.setenv("GEMINI_API_KEY", "test-only")
    monkeypatch.setattr(g.genai, "Client", Timeout)
    with pytest.raises(Failure) as exc:
        answer(QUESTIONS[1])
    assert exc.value.status == 502 and "private" not in str(exc.value)
