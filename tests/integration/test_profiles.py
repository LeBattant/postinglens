import json
import uuid
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.core.errors import PROBLEM_CONTENT_TYPE
from app.db.models import LLMCallPurpose, Profile, User
from app.llm.client import get_llm_client
from app.llm.errors import LLMError
from app.llm.prompts import load_prompt
from app.llm.toolbox import matching_tools
from app.llm.tools import ToolContext
from app.llm.types import ToolCall
from app.services.api_keys import create_user_with_key
from app.services.seed import seed_skill_aliases
from tests.fakes import FakeLLMClient, answer

CV = """Ada Lovelace - Backend developer
2021-03 to now: Backend Developer at Acme. Python, Postgres, k8s.
2019-01 to 2021-02: Junior developer at Initech. Python.
BSc Computer Science, 2018. English (C1), German (native). Looking for remote roles."""


def body(**overrides: Any) -> dict[str, Any]:
    data: dict[str, Any] = {
        "summary": "Backend developer.",
        "skills": ["Python", "postgres"],
        "experience": [
            {
                "title": "Backend Developer",
                "company": "Acme",
                "start": "2021-03",
                "end": None,
                "skills": ["Python", "Postgres", "k8s"],
                "summary": None,
            }
        ],
        "education": [
            {
                "degree": "BSc",
                "field_of_study": "Computer Science",
                "institution": None,
                "year": 2018,
            }
        ],
        "languages": [{"language": "English", "level": "C1"}],
        "preferences": {"work_modes": ["remote"], "locations": [], "titles": [], "seniority": []},
    }
    data.update(overrides)
    return data


@pytest.fixture(autouse=True)
def aliases(db: Session) -> None:
    seed_skill_aliases(db)


@pytest.fixture
def ada(db: Session) -> tuple[User, dict[str, str]]:
    user, key = create_user_with_key(db, name="Ada")
    return user, {"X-API-Key": key}


def _use(client: TestClient, llm: FakeLLMClient) -> FakeLLMClient:
    client.app.dependency_overrides[get_llm_client] = lambda: llm  # type: ignore[attr-defined]
    return llm


def _count(db: Session) -> int:
    return db.scalar(select(func.count()).select_from(Profile)) or 0


# --- from JSON -----------------------------------------------------------------------------


def test_create_from_json_normalizes_skills(
    client: TestClient, ada: tuple[User, dict[str, str]]
) -> None:
    response = client.post(
        "/profiles", json={"name": "Backend CV", "profile": body()}, headers=ada[1]
    )

    assert response.status_code == 201, response.text
    created = response.json()
    assert created["name"] == "Backend CV"
    assert created["raw_text"] is None
    # Canonical names; every skill used in a job also ends up in the top-level list.
    assert created["profile"]["skills"] == ["Python", "PostgreSQL", "Kubernetes"]
    assert created["profile"]["experience"][0]["skills"] == ["Python", "PostgreSQL", "Kubernetes"]


def test_read_and_list_own_profiles(client: TestClient, ada: tuple[User, dict[str, str]]) -> None:
    first = client.post(
        "/profiles", json={"name": "First", "profile": body()}, headers=ada[1]
    ).json()
    second = client.post(
        "/profiles", json={"name": "Second", "profile": body()}, headers=ada[1]
    ).json()

    assert client.get(f"/profiles/{first['id']}", headers=ada[1]).json() == first
    listing = client.get("/profiles", headers=ada[1]).json()
    assert listing["total"] == 2
    assert [p["name"] for p in listing["items"]] == ["Second", "First"]
    assert listing["items"][0] == {
        "id": second["id"],
        "name": "Second",
        "skills": 3,
        "created_at": second["created_at"],
        "updated_at": second["updated_at"],
    }


def test_other_users_cannot_see_a_profile(
    client: TestClient, db: Session, ada: tuple[User, dict[str, str]]
) -> None:
    created = client.post(
        "/profiles", json={"name": "Mine", "profile": body()}, headers=ada[1]
    ).json()
    _, bob_key = create_user_with_key(db, name="Bob")
    bob = {"X-API-Key": bob_key}

    assert client.get(f"/profiles/{created['id']}", headers=bob).status_code == 404
    assert client.get(f"/profiles/{uuid.uuid4()}", headers=bob).status_code == 404
    assert client.get("/profiles", headers=bob).json()["total"] == 0


@pytest.mark.parametrize(
    "payload",
    [
        {"name": "", "profile": body()},
        {"name": "x", "profile": body(rating="10/10")},
        {
            "name": "x",
            "profile": {**body(), "experience": [{**body()["experience"][0], "start": "2021"}]},
        },
        {"name": "x"},
    ],
    ids=["empty-name", "extra-field", "bad-date", "no-profile"],
)
def test_invalid_json_is_422(
    client: TestClient, db: Session, ada: tuple[User, dict[str, str]], payload: dict[str, Any]
) -> None:
    response = client.post("/profiles", json=payload, headers=ada[1])

    assert response.status_code == 422
    assert response.headers["content-type"] == PROBLEM_CONTENT_TYPE
    assert _count(db) == 0


def test_profiles_need_an_api_key(client: TestClient) -> None:
    assert client.post("/profiles", json={"name": "x", "profile": body()}).status_code == 401
    assert client.get("/profiles").status_code == 401


# --- from text -----------------------------------------------------------------------------


def test_create_from_text(client: TestClient, ada: tuple[User, dict[str, str]]) -> None:
    llm = _use(client, FakeLLMClient([answer(body())]))

    response = client.post(
        "/profiles/from-text", json={"name": "Pasted CV", "text": CV}, headers=ada[1]
    )

    assert response.status_code == 201, response.text
    created = response.json()
    assert created["raw_text"] == CV
    assert created["profile"]["skills"] == ["Python", "PostgreSQL", "Kubernetes"]
    (request,) = llm.chat_requests
    system, user = request.messages
    assert system.content == load_prompt("profile_v1").text
    assert user.content is not None and user.content.endswith(f"<cv>\n{CV}\n</cv>")
    assert request.tools == []  # no tool round: skills are normalized in code
    assert request.output is not None and request.output.name == "candidate_profile"
    assert (request.meta.purpose, request.meta.prompt_version) == (
        LLMCallPurpose.PROFILE,
        "profile_v1",
    )


def test_from_text_repairs_once(client: TestClient, ada: tuple[User, dict[str, str]]) -> None:
    bad = body(experience=[{**body()["experience"][0], "start": "2022-01", "end": "2020-01"}])
    llm = _use(client, FakeLLMClient([answer(bad), answer(body())]))

    response = client.post("/profiles/from-text", json={"name": "CV", "text": CV}, headers=ada[1])

    assert response.status_code == 201
    assert "end (2020-01) is before start (2022-01)" in (
        llm.chat_requests[1].messages[-1].content or ""
    )


@pytest.mark.parametrize(
    "script",
    [[answer("not json"), answer({"skills": "everything"})], [LLMError()]],
    ids=["invalid-twice", "provider-down"],
)
def test_from_text_failures_are_502_and_store_nothing(
    client: TestClient, db: Session, ada: tuple[User, dict[str, str]], script: list[Any]
) -> None:
    _use(client, FakeLLMClient(script))

    response = client.post("/profiles/from-text", json={"name": "CV", "text": CV}, headers=ada[1])

    assert response.status_code == 502
    assert _count(db) == 0


def test_from_text_rejects_text_that_is_too_long(
    client: TestClient, ada: tuple[User, dict[str, str]]
) -> None:
    llm = _use(client, FakeLLMClient())

    response = client.post(
        "/profiles/from-text", json={"name": "CV", "text": "x" * 20_001}, headers=ada[1]
    )

    assert response.status_code == 422
    assert llm.chat_requests == []  # rejected before any model call


# --- used by the matching tools ------------------------------------------------------------


def test_get_profile_section_reads_a_created_profile(
    client: TestClient, db: Session, ada: tuple[User, dict[str, str]]
) -> None:
    created = client.post(
        "/profiles", json={"name": "CV", "profile": body()}, headers=ada[1]
    ).json()
    ctx = ToolContext(db=db, user=ada[0], llm=FakeLLMClient(), profile_id=uuid.UUID(created["id"]))

    result = matching_tools().execute(
        ToolCall(id="c1", name="get_profile_section", arguments='{"section": "skills"}'), ctx
    )

    assert json.loads(result.content) == {
        "section": "skills",
        "content": ["Python", "PostgreSQL", "Kubernetes"],
    }
