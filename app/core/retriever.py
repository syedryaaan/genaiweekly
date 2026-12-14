import re

from app import config as c
from app.database import chroma_store as db
from app.embeddings.embedding_model import encode

STOP = {
    "a",
    "an",
    "the",
    "i",
    "my",
    "have",
    "how",
    "many",
    "is",
    "am",
    "are",
    "do",
    "does",
    "or",
    "for",
    "to",
    "be",
    "at",
    "of",
    "it",
    "in",
    "on",
    "what",
    "which",
    "can",
    "me",
    "you",
    "we",
    "they",
    "this",
    "these",
    "student",
    "students",
    "semester",
    "will",
    "must",
    "when",
    "why",
    "where",
    "who",
    "after",
    "before",
    "from",
    "using",
    "university",
    "campus",
    "and",
    "if",
    "within",
    "with",
    "then",
    "about",
    "policy",
    "handbook",
    "please",
    "tell",
    "give",
    "get",
    "need",
    "submit",
    "minimum",
    "required",
    "happens",
    "there",
    "first",
    "receive",
    "appear",
    "rules",
    "much",
    "some",
    "any",
    "information",
}


def terms(s):
    return {w.rstrip("s") for w in re.findall(r"[a-z]{3,}", s.lower()) if w not in STOP}


def retrieve(question):
    q = " ".join(question.split())
    if not q:
        return []
    with db.lock:
        col = db.current()
        if not db.valid(col, db.signature()):
            raise c.Failure("Index missing or stale. Ingest the assigned PDF.")
        data = col.query(
            query_embeddings=encode([q]),
            n_results=min(c.TOP_K, col.count()),
            include=["documents", "metadatas", "distances"],
        )
    rows = []
    keywords = terms(q)
    for cid, doc, meta, distance in zip(
        *(data[k][0] for k in ("ids", "documents", "metadatas", "distances"))
    ):
        score = 1.0 - distance
        if score < c.THRESHOLD or (rows and score < rows[0]["score"] - 0.22):
            continue
        overlap = keywords & terms(doc)
        # Avoid weak matches driven by one generic word in a different domain.
        if not overlap and score < 0.62:
            continue
        if (
            score < 0.52
            and len(overlap) < min(2, len(keywords))
            and len(overlap) / max(1, len(keywords)) < 0.4
        ):
            continue
        if not keywords and not re.search(r"\d", q):
            continue
        if cid not in {r["chunk_id"] for r in rows}:
            rows.append(
                {
                    "chunk_id": cid,
                    "page_number": meta["page_number"],
                    "text": doc,
                    "score": round(score, 5),
                }
            )
    return rows
