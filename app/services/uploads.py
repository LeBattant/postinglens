"""Validation and text extraction for uploaded posting files (PDF or plain text).

The file type is decided by the file's own bytes, not by its name or the Content-Type the client
sent: both are client-controlled. A declared type that disagrees with the content is rejected.
"""

import io
import re
import unicodedata
from dataclasses import dataclass

from pypdf import PdfReader
from pypdf.errors import PdfReadError

from app.core.errors import (
    BadRequestError,
    PayloadTooLargeError,
    UnprocessableError,
    UnsupportedMediaTypeError,
)

PDF = "application/pdf"
TEXT = "text/plain"
EXTENSIONS = {PDF: ".pdf", TEXT: ".txt"}

# A real posting is a page or two. The cap stops a crafted PDF with thousands of pages from
# tying up the server while its text is extracted.
MAX_PDF_PAGES = 20
# Also the limit for pasted text (see app/api/postings.py), so both inputs behave the same.
MAX_TEXT_CHARS = 50_000


@dataclass(frozen=True)
class ValidatedUpload:
    content_type: str  # detected from the bytes, one of EXTENSIONS
    text: str
    filename: str | None  # cleaned, for display only


def validate_upload(
    data: bytes, *, declared_type: str | None, filename: str | None, max_bytes: int
) -> ValidatedUpload:
    if len(data) > max_bytes:
        raise PayloadTooLargeError(f"File is larger than {max_bytes // (1024 * 1024)} MB.")
    if not data:
        raise BadRequestError("File is empty.")

    content_type = _detect_type(data)
    declared = (declared_type or "").split(";")[0].strip().lower()
    # application/octet-stream means "unknown": some clients send it for every file.
    if declared and declared not in (content_type, "application/octet-stream"):
        raise UnsupportedMediaTypeError(
            f"File content is {content_type}, but it was sent as {declared}."
        )

    text = _pdf_text(data) if content_type == PDF else data.decode("utf-8")
    return ValidatedUpload(
        content_type=content_type, text=normalize_text(text), filename=clean_filename(filename)
    )


def _detect_type(data: bytes) -> str:
    if data.startswith(b"%PDF-"):
        return PDF
    if b"\x00" not in data:
        try:
            data.decode("utf-8")
        except UnicodeDecodeError:
            pass
        else:
            return TEXT
    raise UnsupportedMediaTypeError("Only PDF and UTF-8 text files are supported.")


def _pdf_text(data: bytes) -> str:
    try:
        reader = PdfReader(io.BytesIO(data))
        if reader.is_encrypted:
            raise BadRequestError("Password-protected PDFs are not supported.")
        if len(reader.pages) > MAX_PDF_PAGES:
            raise BadRequestError(f"PDF has more than {MAX_PDF_PAGES} pages.")
        text = "\n".join(page.extract_text() or "" for page in reader.pages)
    except PdfReadError as exc:
        raise BadRequestError("The PDF could not be read.") from exc
    if not text.strip():
        # Scanned PDFs are images of text; reading them would need OCR.
        raise UnprocessableError("The PDF contains no text (scanned PDFs are not supported).")
    return text


def normalize_text(text: str) -> str:
    """Same normalization for pasted and uploaded text, so the extractor sees one format."""
    text = unicodedata.normalize("NFC", text).replace("\r\n", "\n").replace("\r", "\n")
    text = re.sub(r"[ \t]+\n", "\n", text)  # trailing spaces
    text = re.sub(r"\n{3,}", "\n\n", text).strip()  # runs of blank lines
    if not text:
        raise UnprocessableError("The posting contains no text.")
    if len(text) > MAX_TEXT_CHARS:
        raise UnprocessableError(f"The posting is longer than {MAX_TEXT_CHARS} characters.")
    return text


def clean_filename(filename: str | None) -> str | None:
    """Keep only a safe display name: last path segment, no control characters, max 255 chars.

    It is stored for display only. Files are saved under generated keys, never under this name.
    """
    if not filename:
        return None
    name = re.split(r"[\\/]", filename)[-1]  # both separators: Windows clients send C:\...\x.pdf
    name = "".join(ch for ch in name if unicodedata.category(ch)[0] != "C").strip()
    return name[:255] or None
