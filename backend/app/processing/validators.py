import io
import zipfile
from pathlib import Path

from fastapi import HTTPException

from app.config import settings

ALLOWED_EXTENSIONS = {".pdf", ".docx", ".txt"}


def validate_extension(filename: str):
    extension = Path(filename).suffix.lower()

    if extension not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=415,
            detail={
                "code": "UNSUPPORTED_TYPE",
                "message": "Only PDF, DOCX and TXT files are supported."
            }
        )


def validate_file_type(filename: str, content: bytes):
    extension = Path(filename).suffix.lower()

    if extension == ".pdf":
        if not content.startswith(b"%PDF-"):
            raise HTTPException(
                status_code=415,
                detail={
                    "code": "TYPE_MISMATCH",
                    "message": "File content does not match PDF extension."
                }
            )

    elif extension == ".docx":
        try:
            with zipfile.ZipFile(io.BytesIO(content)) as archive:
                if "word/document.xml" not in archive.namelist():
                    raise ValueError("Invalid DOCX structure")
        except (zipfile.BadZipFile, ValueError):
            raise HTTPException(
                status_code=415,
                detail={
                    "code": "TYPE_MISMATCH",
                    "message": "File content does not match DOCX extension."
                }
            )

    elif extension == ".txt":
        try:
            content.decode("utf-8")
        except UnicodeDecodeError:
            raise HTTPException(
                status_code=415,
                detail={
                    "code": "TYPE_MISMATCH",
                    "message": "TXT file must contain valid UTF-8 text."
                }
            )


def validate_file_size(content: bytes):
    file_size = len(content)
    max_size = settings.MAX_FILE_MB * 1024 * 1024

    if file_size == 0:
        raise HTTPException(
            status_code=400,
            detail={
                "code": "EMPTY_FILE",
                "message": "Uploaded file is empty."
            }
        )

    if file_size > max_size:
        raise HTTPException(
            status_code=413,
            detail={
                "code": "FILE_TOO_LARGE",
                "message": "File exceeds the maximum allowed size."
            }
        )