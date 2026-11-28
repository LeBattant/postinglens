import uuid

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.errors import PROBLEM_CONTENT_TYPE
from app.db.models import Posting
from app.services.api_keys import create_user_with_key
from app.services.storage import LocalStorage
from app.services.uploads import MAX_TEXT_CHARS
from tests.pdfs import make_pdf

POSTING = "Senior Python Engineer\nRemote (EU)\nSkills: FastAPI, PostgreSQL, AWS"


@pytest.fixture
def ada(db: Session) -> dict[str, str]:
    _, key = create_user_with_key(db, name="Ada")
    return {"X-API-Key": key}


@pytest.fixture
def bob(db: Session) -> dict[str, str]:
    _, key = create_user_with_key(db, name="Bob")
    return {"X-API-Key": key}


def _create(client: TestClient, headers: dict[str, str], text: str = POSTING) -> dict[str, str]:
    response = client.post("/postings", json={"text": text}, headers=headers)
    assert response.status_code == 201, response.text
    return response.json()  # type: ignore[no-any-return]


# --- create from text --------------------------------------------------------------------


def test_create_from_text(client: TestClient, ada: dict[str, str]) -> None:
    body = _create(client, ada, "  " + POSTING.replace("\n", "\r\n") + "\n\n\n")

    assert body["source"] == "text"
    assert body["raw_text"] == POSTING  # normalized: trimmed, \n line endings
    assert body["original_filename"] is None
    uuid.UUID(body["id"])


@pytest.mark.parametrize(
    ("text", "status"),
    [("", 422), ("   \n\t ", 422), ("a" * (MAX_TEXT_CHARS + 1), 422)],
)
def test_create_rejects_empty_or_too_long_text(
    client: TestClient, ada: dict[str, str], text: str, status: int
) -> None:
    response = client.post("/postings", json={"text": text}, headers=ada)

    assert response.status_code == status
    assert response.headers["content-type"] == PROBLEM_CONTENT_TYPE


def test_create_needs_an_api_key(client: TestClient) -> None:
    assert client.post("/postings", json={"text": POSTING}).status_code == 401


# --- upload ------------------------------------------------------------------------------


def test_upload_pdf_stores_file_and_text(
    client: TestClient, ada: dict[str, str], db: Session, storage: LocalStorage
) -> None:
    pdf = make_pdf(["Senior Python Engineer", "Skills: FastAPI"])

    response = client.post(
        "/postings/upload",
        files={"file": ("C:\\Users\\ada\\Desktop\\job ad.pdf", pdf, "application/pdf")},
        headers=ada,
    )

    assert response.status_code == 201, response.text
    body = response.json()
    assert body["source"] == "upload"
    assert body["content_type"] == "application/pdf"
    assert body["original_filename"] == "job ad.pdf"
    assert body["raw_text"] == "Senior Python Engineer\nSkills: FastAPI"

    row = db.get(Posting, uuid.UUID(body["id"]))
    assert row is not None and row.storage_key is not None
    assert row.storage_key.startswith(f"postings/{row.user_id}/")
    assert "job ad" not in row.storage_key  # the user's file name never becomes a path
    assert storage.get(row.storage_key) == pdf


def test_upload_text_file(client: TestClient, ada: dict[str, str]) -> None:
    response = client.post(
        "/postings/upload",
        files={"file": ("posting.txt", POSTING.encode(), "text/plain")},
        headers=ada,
    )

    assert response.status_code == 201
    assert response.json()["raw_text"] == POSTING


@pytest.mark.parametrize(
    ("filename", "data", "content_type", "status"),
    [
        ("photo.png", b"\x89PNG\r\n\x1a\n\x00\x00", "image/png", 415),
        ("fake.pdf", b"just text pretending", "application/pdf", 415),
        ("scan.pdf", make_pdf([""]), "application/pdf", 422),
        ("empty.txt", b"", "text/plain", 400),
    ],
)
def test_upload_rejects_bad_files_and_stores_nothing(
    client: TestClient,
    ada: dict[str, str],
    db: Session,
    storage: LocalStorage,
    filename: str,
    data: bytes,
    content_type: str,
    status: int,
) -> None:
    response = client.post(
        "/postings/upload", files={"file": (filename, data, content_type)}, headers=ada
    )

    assert response.status_code == status
    assert response.headers["content-type"] == PROBLEM_CONTENT_TYPE
    assert db.scalar(select(Posting)) is None
    assert not storage.root.exists() or not any(storage.root.rglob("*.*"))


def test_upload_too_large_is_413(client: TestClient, ada: dict[str, str]) -> None:
    small_limit = Settings(_env_file=None, max_upload_bytes=10)  # type: ignore[call-arg]
    client.app.dependency_overrides[get_settings] = lambda: small_limit  # type: ignore[attr-defined]

    response = client.post(
        "/postings/upload", files={"file": ("p.txt", b"a" * 11, "text/plain")}, headers=ada
    )

    assert response.status_code == 413


def test_file_is_removed_if_the_database_insert_fails(
    client: TestClient,
    ada: dict[str, str],
    db: Session,
    storage: LocalStorage,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    # Fail only the commit that inserts the posting. Other commits in the request (last_used_at,
    # the rate limiter) must go through, or the request fails before the code under test runs
    # and this test passes for the wrong reason.
    real_commit = db.commit

    def commit_failing_for_postings() -> None:
        if any(isinstance(obj, Posting) for obj in db.new):
            raise RuntimeError("database went away")
        real_commit()

    calls: list[str] = []
    real_put, real_delete = storage.put, storage.delete
    monkeypatch.setattr(db, "commit", commit_failing_for_postings)
    monkeypatch.setattr(storage, "put", lambda k, d, c: (calls.append("put"), real_put(k, d, c)))
    monkeypatch.setattr(storage, "delete", lambda k: (calls.append("delete"), real_delete(k)))

    response = client.post(
        "/postings/upload", files={"file": ("p.txt", POSTING.encode(), "text/plain")}, headers=ada
    )

    assert response.status_code == 500
    assert calls == ["put", "delete"]  # the file was written, then removed by the cleanup
    assert not any(storage.root.rglob("*.txt"))


# --- read and list -----------------------------------------------------------------------


def test_get_own_posting(client: TestClient, ada: dict[str, str]) -> None:
    created = _create(client, ada)

    response = client.get(f"/postings/{created['id']}", headers=ada)

    assert response.status_code == 200
    assert response.json() == created


def test_another_users_posting_is_404_like_a_missing_one(
    client: TestClient, ada: dict[str, str], bob: dict[str, str]
) -> None:
    adas = _create(client, ada)

    as_bob = client.get(f"/postings/{adas['id']}", headers=bob)
    missing = client.get(f"/postings/{uuid.uuid4()}", headers=bob)

    assert as_bob.status_code == missing.status_code == 404
    assert as_bob.json()["detail"] == missing.json()["detail"]


def test_invalid_posting_id_is_422(client: TestClient, ada: dict[str, str]) -> None:
    assert client.get("/postings/not-a-uuid", headers=ada).status_code == 422


def test_list_shows_only_own_postings_newest_first(
    client: TestClient, ada: dict[str, str], bob: dict[str, str]
) -> None:
    first = _create(client, ada, "First posting")
    second = _create(client, ada, "Second posting")
    _create(client, bob, "Bob's posting")

    body = client.get("/postings", headers=ada).json()

    assert body["total"] == 2
    assert [item["id"] for item in body["items"]] == [second["id"], first["id"]]
    assert body["items"][0]["preview"] == "Second posting"
    assert "raw_text" not in body["items"][0]  # lists stay small


def test_list_pagination_covers_every_posting_once(client: TestClient, ada: dict[str, str]) -> None:
    created = {_create(client, ada, f"Posting {i}")["id"] for i in range(5)}

    pages = [client.get(f"/postings?limit=2&offset={o}", headers=ada).json() for o in (0, 2, 4)]

    assert [len(p["items"]) for p in pages] == [2, 2, 1]
    assert {item["id"] for p in pages for item in p["items"]} == created
    assert all(p["total"] == 5 for p in pages)


@pytest.mark.parametrize("query", ["limit=0", "limit=101", "offset=-1"])
def test_list_rejects_bad_pagination(client: TestClient, ada: dict[str, str], query: str) -> None:
    assert client.get(f"/postings?{query}", headers=ada).status_code == 422
