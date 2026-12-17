
import io
import zipfile

import pytest
from fastapi import HTTPException

from app.processing.validators import (
    validate_extension,
    validate_file_size,
    validate_file_type,
)


@pytest.mark.parametrize(
    "filename",
    ["report.pdf", "report.docx", "report.txt", "REPORT.PDF"]
)
def test_valid_extension(filename):
    assert validate_extension(filename) is None


def test_invalid_extension():
    with pytest.raises(HTTPException) as error:
        validate_extension("report.xlsx")

    assert error.value.status_code == 415
    assert error.value.detail["code"] == "UNSUPPORTED_TYPE"


def test_valid_pdf_type():
    validate_file_type("report.pdf", b"%PDF-1.7 sample content")


def test_pdf_type_mismatch():
    with pytest.raises(HTTPException) as error:
        validate_file_type("report.pdf", b"This is not a PDF")

    assert error.value.status_code == 415
    assert error.value.detail["code"] == "TYPE_MISMATCH"


def test_valid_docx_type():
    buffer = io.BytesIO()

    with zipfile.ZipFile(buffer, "w") as archive:
        archive.writestr("word/document.xml", "<document/>")

    validate_file_type("report.docx", buffer.getvalue())


def test_docx_type_mismatch():
    with pytest.raises(HTTPException) as error:
        validate_file_type("report.docx", b"Not a DOCX file")

    assert error.value.detail["code"] == "TYPE_MISMATCH"


def test_valid_txt_type():
    validate_file_type("report.txt", b"Hello, this is a text file.")


def test_txt_type_mismatch():
    with pytest.raises(HTTPException) as error:
        validate_file_type("report.txt", b"\xff\xfe\xfa")

    assert error.value.detail["code"] == "TYPE_MISMATCH"


def test_empty_file():
    with pytest.raises(HTTPException) as error:
        validate_file_size(b"")

    assert error.value.status_code == 400
    assert error.value.detail["code"] == "EMPTY_FILE"


def test_valid_file_size():
    validate_file_size(b"Hello, document!")


def test_file_too_large():
    large_content = b"A" * (10 * 1024 * 1024 + 1)

    with pytest.raises(HTTPException) as error:
        validate_file_size(large_content)

    assert error.value.status_code == 413
    assert error.value.detail["code"] == "FILE_TOO_LARGE"
