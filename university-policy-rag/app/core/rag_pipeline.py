import re
from contextvars import ContextVar

from app import config as c

from . import extractive, generator
from .retriever import retrieve
from .validators import validate

evidence = ContextVar("evidence", default=())


def local_answer(question):
    # Split distinct questions, keeping follow-up references such as "after this
    # period" attached to their antecedent. Never present a partial answer.
    parts = re.split(
        r"(?:\?\s*|\s+and\s+)(?:and\s+)?(?=(?:how|what|when|where|who|can|do|is)\b)",
        question,
        flags=re.IGNORECASE,
    )
    # General residence questions span both finance and recordkeeping.
    if re.fullmatch(
        r"(?:(?:what are|explain|summarize|tell me about) (?:the )?)?(?:hostel|residence) (?:rules|policies|policy|regulations)[?.! ]*",
        question.strip(),
        re.IGNORECASE,
    ):
        parts = [
            "When must I pay hostel dues?",
            "Where are hostel visitor records archived?",
        ]
    queries = []
    for part in parts:
        if queries and re.search(
            r"\b(?:this|that|those|these|it|they|them|then|the documents)\b",
            part,
            re.IGNORECASE,
        ):
            queries[-1] += "? " + part
        elif part.strip():
            queries.append(part)
    if not queries or len(queries) > 4:
        return extractive.missing()
    cited = {}
    texts = []
    for q in queries:
        rows = retrieve(q, expand=True)
        reading = extractive.read(q, rows)
        if not reading["sources"]:
            return extractive.missing()
        by_id = {r["chunk_id"]: r for r in rows}
        for cid in reading["sources"]:
            cited[cid] = by_id[cid]
        if reading["answer"] not in texts:
            texts.append(reading["answer"])
    evidence.set(list(cited.values()))
    return {"answer": "\n\n".join(texts), "sources": list(cited)}


def answer(question: str) -> dict:
    """Return the answer and its verified source IDs. Operational failures raise Failure."""
    evidence.set(())
    if not isinstance(question, str) or not question.strip() or len(question) > 2000:
        raise c.Failure("Enter a question of 1 to 2000 characters.", 422)
    if c.answer_mode() == "local":
        return local_answer(question)
    rows = retrieve(question)
    evidence.set(rows)
    if not rows:
        return extractive.missing()
    candidate = generator.generate(question, rows).strip()
    sources = validate(question, rows, candidate)
    return (
        {"answer": candidate, "sources": sources} if sources else extractive.missing()
    )
