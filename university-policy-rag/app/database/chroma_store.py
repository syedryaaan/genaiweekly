import hashlib
from datetime import datetime, timezone
from functools import lru_cache
from threading import RLock

import chromadb
from chromadb.config import Settings

from app import config as c

lock = RLock()


@lru_cache(maxsize=2)
def client(path):
    return chromadb.PersistentClient(
        path=str(path), settings=Settings(anonymized_telemetry=False)
    )


def fingerprint():
    try:
        return hashlib.sha256(c.PDF.read_bytes()).hexdigest()
    except OSError:
        raise c.Failure(
            "Assigned PDF missing or unreadable. Check PDF_PATH.", 404
        ) from None


def signature():
    return {
        "sha256": fingerprint(),
        "model": c.EMBED,
        "dimension": c.DIM,
        "size": c.SIZE,
        "overlap": c.OVERLAP,
        "document": c.PDF.name,
        "parser": 1,
    }


def current():
    try:
        return client(c.DB).get_collection(c.NAME, embedding_function=None)
    except chromadb.errors.NotFoundError:
        return None


def valid(col, sig):
    if col is None or not col.metadata:
        return False
    m = col.metadata
    if any(m.get(k) != v for k, v in sig.items()) or m.get("hnsw:space") != "cosine":
        return False
    if not col.count() or col.count() != m.get("chunks"):
        return False
    return len(col.peek(1)["embeddings"][0]) == c.DIM


def stats():
    with lock:
        col = current()
        m = col.metadata if col is not None else {}
        sig = signature()
        return {
            "ready": valid(col, sig),
            "collection": c.NAME,
            "document": c.PDF.name,
            "pages": m.get("pages", 0),
            "chunks": col.count() if col is not None else 0,
            "sha256": sig["sha256"],
            "indexed_at": m.get("indexed_at"),
            "embedding": c.EMBED,
            "dimension": c.DIM,
            "gemini_model": c.MODEL,
            "configured": bool(c.key()),
            "answer_mode": c.answer_mode(),
        }


def replace(sig, rows, vectors, pages):
    db = client(c.DB)
    meta = {
        **sig,
        "hnsw:space": "cosine",
        "pages": pages,
        "chunks": len(rows),
        "indexed_at": datetime.now(timezone.utc).isoformat(),
    }
    if current() is not None:
        db.delete_collection(c.NAME)
    col = db.create_collection(c.NAME, metadata=meta, embedding_function=None)
    col.upsert(
        ids=[r["chunk_id"] for r in rows],
        documents=[r["text"] for r in rows],
        metadatas=[
            {k: v for k, v in r.items() if k not in ("chunk_id", "text")} for r in rows
        ],
        embeddings=vectors,
    )
    if not valid(col, sig):
        raise c.Failure("Index validation failed. Rebuild the collection.")


def clear():
    with lock:
        if current() is not None:
            client(c.DB).delete_collection(c.NAME)
