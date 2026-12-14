from pathlib import Path

import pymupdf

from app import config as c


def load_pdf(path=None, expected=None):
    path = Path(path or c.PDF)
    if not path.is_file():
        raise c.Failure("Assigned PDF missing. Check PDF_PATH and data directory.", 404)
    pages, blank = [], []
    try:
        with pymupdf.open(path) as doc:
            if doc.needs_pass or not doc.is_pdf:
                raise c.Failure("PDF is locked or invalid.", 422)
            if expected and len(doc) != expected:
                raise c.Failure(f"Expected {expected} pages, found {len(doc)}.", 422)
            for i, page in enumerate(doc, 1):
                text = page.get_text("text").strip()
                if not text or "\ufffd" in text:
                    blank.append(i)
                pages.append(
                    {
                        "document_name": path.name,
                        "page_number": i,
                        "text": text,
                        "content_type": "text",
                    }
                )
    except c.Failure:
        raise
    except Exception:  # noqa: BLE001 - isolate failures without exposing internal paths
        raise c.Failure(f"PDF read failed near page {len(pages) + 1}.", 422) from None
    if blank:
        raise c.Failure(f"Check blank pages or run OCR on pages {blank}.", 422)
    return pages
