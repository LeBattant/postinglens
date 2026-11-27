import uuid
from collections.abc import Iterator
from pathlib import Path

import boto3
import pytest
from moto import mock_aws

from app.core.config import Settings
from app.services.storage import LocalStorage, S3Storage, get_storage, posting_upload_key

BUCKET = "postinglens-uploads-test"


def test_upload_key_is_generated_under_the_user() -> None:
    user_id = uuid.uuid4()

    key = posting_upload_key(user_id, ".pdf")

    prefix, owner, name = key.split("/")
    assert (prefix, owner) == ("postings", str(user_id))
    assert name.endswith(".pdf")
    uuid.UUID(name.removesuffix(".pdf"))  # the file name is a fresh UUID
    assert posting_upload_key(user_id, ".pdf") != key


def test_local_storage_round_trip(tmp_path: Path) -> None:
    storage = LocalStorage(tmp_path)

    storage.put("postings/u/file.txt", b"hello", "text/plain")

    assert storage.get("postings/u/file.txt") == b"hello"
    assert (tmp_path / "postings" / "u" / "file.txt").exists()
    storage.delete("postings/u/file.txt")
    storage.delete("postings/u/file.txt")  # deleting twice is fine
    assert not (tmp_path / "postings" / "u" / "file.txt").exists()


@pytest.mark.parametrize("key", ["../outside.txt", "postings/../../outside.txt"])
def test_local_storage_refuses_keys_outside_its_root(tmp_path: Path, key: str) -> None:
    storage = LocalStorage(tmp_path / "root")

    with pytest.raises(ValueError, match="escapes"):
        storage.put(key, b"x", "text/plain")
    assert not (tmp_path / "outside.txt").exists()


@pytest.fixture
def s3() -> Iterator[S3Storage]:
    with mock_aws():  # moto: an in-memory S3, no network or AWS account involved
        client = boto3.client("s3", region_name="eu-west-1")
        client.create_bucket(
            Bucket=BUCKET, CreateBucketConfiguration={"LocationConstraint": "eu-west-1"}
        )
        yield S3Storage(BUCKET, client)


def test_s3_storage_round_trip_keeps_content_type(s3: S3Storage) -> None:
    s3.put("postings/u/job.pdf", b"%PDF-1.7 ...", "application/pdf")

    assert s3.get("postings/u/job.pdf") == b"%PDF-1.7 ..."
    head = s3.client.head_object(Bucket=BUCKET, Key="postings/u/job.pdf")
    assert head["ContentType"] == "application/pdf"

    s3.delete("postings/u/job.pdf")
    assert s3.client.list_objects_v2(Bucket=BUCKET).get("KeyCount") == 0


def test_settings_require_a_bucket_for_s3() -> None:
    with pytest.raises(ValueError, match="S3_BUCKET is required"):
        Settings(_env_file=None, storage_backend="s3")  # type: ignore[call-arg]


@pytest.mark.parametrize(
    ("overrides", "expected"),
    [({}, LocalStorage), ({"storage_backend": "s3", "s3_bucket": BUCKET}, S3Storage)],
)
def test_get_storage_picks_the_configured_backend(
    monkeypatch: pytest.MonkeyPatch, overrides: dict[str, str], expected: type
) -> None:
    settings = Settings(_env_file=None, **overrides)  # type: ignore[arg-type]
    monkeypatch.setattr("app.services.storage.get_settings", lambda: settings)
    monkeypatch.setenv("AWS_DEFAULT_REGION", "eu-west-1")  # boto3 needs a region to build a client

    storage = get_storage.__wrapped__()  # bypass lru_cache: build a fresh one

    assert isinstance(storage, expected)
