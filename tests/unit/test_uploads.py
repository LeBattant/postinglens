import pytest

from app.core.errors import (
    BadRequestError,
    PayloadTooLargeError,
    UnprocessableError,
    UnsupportedMediaTypeError,
)
from app.services.uploads import (
    MAX_PDF_PAGES,
    MAX_TEXT_CHARS,
    PDF,
    TEXT,
    clean_filename,
    normalize_text,
    validate_upload,
)
from tests.pdfs import encrypt_pdf, make_pdf

MB = 1024 * 1024


def _validate(data: bytes, declared: str | None = None, filename: str | None = "x"):  # type: ignore[no-untyped-def]
    return validate_upload(data, declared_type=declared, filename=filename, max_bytes=MB)


def test_pdf_text_is_extracted() -> None:
    upload = _validate(make_pdf(["Senior Python Engineer", "Remote, EU"]), PDF, "job.pdf")

    assert upload.content_type == PDF
    assert upload.text == "Senior Python Engineer\nRemote, EU"
    assert upload.filename == "job.pdf"


def test_utf8_text_file_is_accepted() -> None:
    upload = _validate("Développeur Python\r\nÀ distance\r\n".encode(), TEXT)

    assert upload.content_type == TEXT
    assert upload.text == "Développeur Python\nÀ distance"


def test_type_comes_from_content_not_from_name_or_header() -> None:
    upload = _validate(make_pdf(["hello"]), declared="application/octet-stream", filename="a.txt")

    assert upload.content_type == PDF


def test_declared_type_that_contradicts_content_is_415() -> None:
    with pytest.raises(UnsupportedMediaTypeError, match="sent as text/plain"):
        _validate(make_pdf(["hello"]), declared="text/plain; charset=utf-8")


@pytest.mark.parametrize(
    "data",
    [
        b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR",  # an image
        b"PK\x03\x04\x14\x00\x06\x00",  # a .docx (zip)
        "caf\xe9".encode("latin-1"),  # text, but not UTF-8
    ],
)
def test_other_file_types_are_415(data: bytes) -> None:
    with pytest.raises(UnsupportedMediaTypeError):
        _validate(data)


def test_too_large_is_413() -> None:
    with pytest.raises(PayloadTooLargeError):
        validate_upload(b"a" * (MB + 1), declared_type=TEXT, filename=None, max_bytes=MB)


def test_empty_file_is_400() -> None:
    with pytest.raises(BadRequestError, match="empty"):
        _validate(b"")


def test_scanned_pdf_without_text_is_422() -> None:
    with pytest.raises(UnprocessableError, match="scanned"):
        _validate(make_pdf([""]))


def test_encrypted_pdf_is_400() -> None:
    with pytest.raises(BadRequestError, match="Password-protected"):
        _validate(encrypt_pdf(make_pdf(["secret posting"])))


def test_pdf_with_too_many_pages_is_400() -> None:
    with pytest.raises(BadRequestError, match="pages"):
        _validate(make_pdf(["page"] * (MAX_PDF_PAGES + 1)))


@pytest.mark.parametrize("data", [b"%PDF-1.7\nnot really a pdf", make_pdf(["hello"])[:120]])
def test_broken_pdf_is_400(data: bytes) -> None:
    with pytest.raises(BadRequestError, match="could not be read"):
        _validate(data)


def test_normalize_text_tidies_whitespace() -> None:
    assert normalize_text("  Title  \r\n\r\n\r\n\r\nBody\t \nEnd  ") == "Title\n\nBody\nEnd"


def test_normalize_text_rejects_blank_and_too_long() -> None:
    with pytest.raises(UnprocessableError, match="no text"):
        normalize_text(" \n\t ")
    with pytest.raises(UnprocessableError, match="longer than"):
        normalize_text("a" * (MAX_TEXT_CHARS + 1))


@pytest.mark.parametrize(
    ("raw", "clean"),
    [
        ("job.pdf", "job.pdf"),
        ("../../etc/passwd", "passwd"),
        ("C:\\Users\\me\\Desktop\\job.pdf", "job.pdf"),
        ("evil\r\nname\x00.pdf", "evilname.pdf"),
        ("a" * 300 + ".pdf", "a" * 255),
        ("../", None),
        ("", None),
        (None, None),
    ],
)
def test_clean_filename(raw: str | None, clean: str | None) -> None:
    assert clean_filename(raw) == clean
