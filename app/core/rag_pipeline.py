from contextvars import ContextVar

from app import config as c

from . import generator
from .retriever import retrieve
from .validators import validate

evidence = ContextVar("evidence", default=())


def answer(question: str) -> dict:
    """Return the answer and its verified source IDs. Operational failures raise Failure."""
    evidence.set(())
    if not isinstance(question, str) or not question.strip() or len(question) > 2000:
        raise c.Failure("Enter a question of 1 to 2000 characters.", 422)
    rows = retrieve(question)
    evidence.set(rows)
    missing = {"answer": c.MISSING, "sources": []}
    if not rows:
        return missing
    candidate = generator.generate(question, rows).strip()
    sources = validate(question, rows, candidate)
    return {"answer": candidate, "sources": sources} if sources else missing
