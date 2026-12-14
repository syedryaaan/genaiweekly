from app.database import chroma_store as db
from app.embeddings.embedding_model import encode

from .chunker import chunks
from .pdf_loader import load_pdf


def ingest(rebuild=False):
    with db.lock:
        sig = db.signature()
        reused = not rebuild and db.valid(db.current(), sig)
        if not reused:
            pages = load_pdf()
            rows = list(chunks(pages))
            vectors = encode([row["text"] for row in rows])
            db.replace(sig, rows, vectors, len(pages))
        return {**db.stats(), "reused": reused}
