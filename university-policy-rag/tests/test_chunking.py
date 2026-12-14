import itertools

from app.ingestion.chunker import chunks, split
from app.ingestion.pdf_loader import load_pdf


def test_repeatable():
    pages = load_pdf()
    rows = list(chunks(pages))
    assert rows == list(chunks(pages))
    assert len({r["chunk_id"] for r in rows}) == len(rows)
    assert {r["page_number"] for r in rows} == set(range(1, 51))
    assert all(r["text"].strip() and len(r["text"]) <= 800 for r in rows)


def test_overlap():
    s = "One line of text. Another line.\n" * 20
    parts = list(split(s, 80, 13))
    assert all(a[-13:] == b[:13] for a, b in itertools.pairwise(parts))
    assert parts[0] + "".join(b[13:] for b in parts[1:]) == s
