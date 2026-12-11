from pathlib import Path

from app.processing.extractors import (
    extract_docx,
    extract_pdf,
    extract_txt,
)


def test_extract_pdf():
    pdf_path = Path("tests/sample.pdf")

    pages = extract_pdf(pdf_path)

    assert len(pages) == 2

    assert pages[0]["page_number"] == 1
    assert pages[1]["page_number"] == 2

    assert "Document Chat Assistant" in pages[0]["text"]
    assert "PDF Extraction Testing" in pages[1]["text"]

    assert pages[0]["section"] is None
    assert pages[1]["section"] is None


def test_extract_docx():
    docx_path = Path("tests/sample.docx")

    pages = extract_docx(docx_path)

    assert len(pages) == 4

    assert pages[0]["text"] == "Introduction"
    assert pages[0]["section"] == "Introduction"

    assert pages[1]["text"] == "This is the introduction section."
    assert pages[1]["section"] == "Introduction"

    assert pages[2]["text"] == "Requirements"
    assert pages[2]["section"] == "Requirements"

    assert pages[3]["text"] == "Python is required for this project."
    assert pages[3]["section"] == "Requirements"

    assert all(page["page_number"] is None for page in pages)


def test_extract_txt():
    txt_path = Path("tests/sample.txt")

    pages = extract_txt(txt_path)

    assert len(pages) == 1

    assert pages[0]["page_number"] is None
    assert pages[0]["section"] is None

    assert "Document Chat Assistant" in pages[0]["text"]
    assert "We are testing TXT extraction." in pages[0]["text"]