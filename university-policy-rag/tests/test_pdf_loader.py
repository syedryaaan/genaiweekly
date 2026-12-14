import pymupdf
import pytest

from app.config import Failure
from app.ingestion.pdf_loader import load_pdf


def test_pages():
    pages = load_pdf()
    assert [p["page_number"] for p in pages] == list(range(1, 51))
    assert all(f"Document Page {i} of 50" in p["text"] for i, p in enumerate(pages, 1))


def test_missing(tmp_path):
    with pytest.raises(Failure, match="missing"):
        load_pdf(tmp_path / "missing.pdf")


def test_blank_and_count(tmp_path):
    path = tmp_path / "blank.pdf"
    with pymupdf.open() as pdf:
        pdf.new_page()
        pdf.save(path)
    with pytest.raises(Failure, match="found 1"):
        load_pdf(path)
    with pytest.raises(Failure, match="OCR"):
        load_pdf(path, 1)
