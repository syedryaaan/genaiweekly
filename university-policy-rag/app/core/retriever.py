import re

import numpy as np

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
    "mirai",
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


def query_text(question):
    # Search with handbook terminology, never inject policy values or page IDs.
    q = " ".join(question.split())
    for alias, phrase in (
        (r"\bhall tickets?\b", "admit card"),
        (r"\bhostellers?\b", "hostel residents"),
        (r"\b(?:sick leave|illness leave)\b", "medical leave"),
        (r"\b(?:attended|attending)\b", "attendance"),
        (r"\b(?:outfit|clothes|dress|wear)\b", "dress code"),
    ):
        q = re.sub(alias, phrase, q, flags=re.IGNORECASE)
    if (
        re.search(r"\b(?:sick|doctor|illness)\b", q, re.IGNORECASE)
        and "medical leave" not in q.casefold()
    ):
        q += " medical leave"
    if re.search(r"\b(?:hostel|library|academic)\b.*\bfees?\b", q, re.IGNORECASE):
        q += " outstanding dues"
    if re.search(
        r"\b(?:medical certificate|medical proof|doctor.s note)\b", q, re.IGNORECASE
    ):
        q += " medical leave supporting documents"
    if re.search(r"\bdues\b", q, re.IGNORECASE):
        q += " fee payment"
    return q


def complete_pages(col, vector, rows):
    """Get sibling chunks for the selected parent pages. Never add another page."""
    if not rows:
        return []
    pages = list(dict.fromkeys(r["page_number"] for r in rows))
    data = col.get(
        where={"page_number": {"$in": pages}},
        include=["documents", "metadatas", "embeddings"],
    )
    existing = {r["chunk_id"] for r in rows}
    expanded = rows.copy()
    for cid, doc, meta, vec in zip(
        *(data[k] for k in ("ids", "documents", "metadatas", "embeddings"))
    ):
        if cid not in existing:
            expanded.append(
                {
                    "chunk_id": cid,
                    "page_number": meta["page_number"],
                    "text": doc,
                    "score": round(float(np.dot(vector, vec)), 5),
                    "linked": True,
                }
            )
    return expanded


def retrieve(question, *, expand=False):
    q = query_text(question)
    if not q:
        return []
    with db.lock:
        col = db.current()
        if not db.valid(col, db.signature()):
            raise c.Failure("Index missing or stale. Ingest the assigned PDF.")
        vector = encode([q])[0]
        data = col.query(
            query_embeddings=[vector],
            n_results=min(c.TOP_K * 6, col.count()),
            include=["documents", "metadatas", "distances"],
        )
        rows = filter_matches(q, data)
        return complete_pages(col, vector, rows) if expand else rows


def filter_matches(q, data):
    rows = []
    keywords = terms(q)
    templates = set()
    for cid, doc, meta, distance in zip(
        *(data[k][0] for k in ("ids", "documents", "metadatas", "distances"))
    ):
        score = 1.0 - distance
        if score < c.THRESHOLD or (rows and score < rows[0]["score"] - 0.22):
            continue
        body = (
            doc.split("Operational Compliance Note")[0]
            if "compliance" not in q.lower() and "escalat" not in q.lower()
            else doc
        )
        overlap = keywords & terms(body)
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
        # Repeated ten times in some subjects. A row with a unique rule
        # should not be displaced by copies differing only in page labels.
        template = re.sub(r"\d+", "#", doc) if "Reference Clause" in doc else doc
        if template not in templates:
            templates.add(template)
            rows.append(
                {
                    "chunk_id": cid,
                    "page_number": meta["page_number"],
                    "text": doc,
                    "score": round(score, 5),
                }
            )
    return rows[: c.TOP_K]
