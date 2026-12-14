from app import config as c

from .text_cleaner import clean


def boundary(window, minimum, separators=("\n\n", "\n", ". ", " ")):
    if not separators:
        return len(window)
    sep = separators[0]
    pos = window.rfind(sep, minimum)
    return pos + len(sep) if pos >= 0 else boundary(window, minimum, separators[1:])


def split(text, size, overlap):
    if not 0 <= overlap < size:
        raise ValueError("Overlap must be smaller than chunk size.")
    start = 0
    while start < len(text):
        end = start + size
        if end < len(text):
            end = start + boundary(text[start:end], max(overlap, size // 2))
        yield text[start:end]
        if end >= len(text):
            break
        start = end - overlap


def chunks(pages):
    for page in pages:
        n = page["page_number"]
        body = clean(page["text"])
        if not body:
            raise c.Failure(f"Page {n} has no usable body. Check OCR.", 422)
        seen = set()
        for piece in split(body, c.SIZE, c.OVERLAP):
            if not piece.strip() or piece in seen:
                continue
            seen.add(piece)
            yield {
                **page,
                "text": piece,
                "chunk_id": f"page_{n:03}_chunk_{len(seen):03}",
            }
