from docx import Document
from pypdf import PdfReader


def extract_pdf(file_path):
    reader = PdfReader(file_path)

    pages = []

    for page_number, page in enumerate(reader.pages, start=1):
        text = page.extract_text() or ""

        pages.append({
            "page_number": page_number,
            "section": None,
            "text": text
        })

    return pages


def extract_docx(file_path):
    document = Document(file_path)

    pages = []
    current_section = None

    for paragraph in document.paragraphs:
        text = paragraph.text.strip()

        if not text:
            continue

        if paragraph.style.name.startswith("Heading"):
            current_section = text

        pages.append({
            "page_number": None,
            "section": current_section,
            "text": text
        })

    return pages


def extract_txt(file_path):
    try:
        text = file_path.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        text = file_path.read_text(encoding="latin-1")

    return [{
        "page_number": None,
        "section": None,
        "text": text
    }]