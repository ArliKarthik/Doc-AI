from pathlib import Path

from app.processing.chunker import Chunker
from app.processing.extractors import (
    extract_docx,
    extract_pdf,
    extract_txt,
)


def test_chunk_pdf():
    pages = extract_pdf(Path("tests/sample.pdf"))

    chunks = Chunker().chunk_pdf(pages)

    assert len(chunks) > 0
    assert all(chunk["page_number"] is not None for chunk in chunks)
    assert all(len(chunk["content"]) >= 30 for chunk in chunks)


def test_chunk_docx():
    paragraphs = extract_docx(Path("tests/sample.docx"))

    chunks = Chunker().chunk_docx(paragraphs)

    assert len(chunks) > 0
    assert all(chunk["page_number"] is None for chunk in chunks)
    assert all(len(chunk["content"]) >= 30 for chunk in chunks)


def test_chunk_txt():
    pages = extract_txt(Path("tests/sample.txt"))

    chunks = Chunker().chunk_txt(pages)

    assert len(chunks) > 0
    assert all(chunk["section"].startswith("Part ") for chunk in chunks)
    assert all(len(chunk["content"]) >= 30 for chunk in chunks)