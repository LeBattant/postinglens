"""Access control for every route, from one table (step 2.3).

CASES lists each API operation once. Guard tests compare it with the app's real routes, so a new
endpoint fails CI until it is added here and gets the same checks:

- no API key, or a wrong one: 401
- another user's posting or profile in the path or query: 404, exactly like an ID that does not
  exist (an attacker cannot tell "exists, not yours" from "does not exist")
- an empty token bucket: 429, before any work (and before any model call)
- routes that can reach the LLM carry the LLM rate limit
"""

import uuid
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from datetime import UTC, date, datetime
from typing import Any

import pytest
from fastapi.routing import APIRoute, iter_route_contexts
from fastapi.testclient import TestClient
from sqlalchemy import update
from sqlalchemy.orm import Session

from app.api.deps import charge_llm_request
from app.db.models import ApiKey, Extraction, ExtractionStatus, User
from app.llm.client import get_llm_client, get_optional_llm_client
from app.main import create_app
from app.services.api_keys import create_user_with_key
from app.services.candidate_profile import CandidateProfile
from app.services.matches import create_match
from app.services.postings import create_text_posting
from app.services.profiles import create_profile
from tests.fakes import FakeLLMClient

PUBLIC = {("GET", "/health"), ("GET", "/ready")}

PROFILE = {
    "summary": None,
    "skills": ["Python"],
    "experience": [],
    "education": [],
    "languages": [],
    "preferences": {"work_modes": [], "locations": [], "titles": [], "seniority": []},
}
REQUIREMENTS = {
    "title": "Backend Engineer",
    "company": None,
    "location": None,
    "work_mode": None,
    "seniority": None,
    "required_skills": ["Python"],
    "nice_to_have_skills": [],
    "years_of_experience": {"min": None, "max": None},
    "education": None,
    "languages": [],
    "deadline": None,
}


@dataclass(frozen=True)
class World:
    """Ada owns one of everything; Bob owns nothing."""

    ada: dict[str, str]
    bob: dict[str, str]
    posting_id: uuid.UUID
    profile_id: uuid.UUID


@dataclass(frozen=True)
class Case:
    method: str
    path: str  # as in the OpenAPI schema, with {posting_id} / {profile_id}
    kwargs: Callable[[World], dict[str, Any]] = lambda w: {}
    owned: bool = False  # the request names a posting or profile, so another user must get 404

    @property
    def id(self) -> str:
        return f"{self.method} {self.path}"

    def url(self, posting_id: uuid.UUID, profile_id: uuid.UUID) -> str:
        return self.path.format(posting_id=posting_id, profile_id=profile_id)


CASES = [
    Case("GET", "/me"),
    Case("POST", "/postings", lambda w: {"json": {"text": "Backend Engineer, Python."}}),
    Case(
        "POST",
        "/postings/upload",
        lambda w: {"files": {"file": ("p.txt", b"Backend Engineer, Python.", "text/plain")}},
    ),
    Case("GET", "/postings"),
    Case("GET", "/postings/{posting_id}", owned=True),
    Case("POST", "/postings/{posting_id}/extractions", owned=True),
    Case("GET", "/postings/{posting_id}/extractions", owned=True),
    Case("POST", "/profiles", lambda w: {"json": {"name": "CV", "profile": PROFILE}}),
    Case("POST", "/profiles/from-text", lambda w: {"json": {"name": "CV", "text": "Python dev."}}),
    Case("GET", "/profiles"),
    Case("GET", "/profiles/{profile_id}", owned=True),
    Case(
        "POST",
        "/postings/{posting_id}/matches",
        lambda w: {"params": {"profile_id": str(w.profile_id)}},
        owned=True,
    ),
    Case("GET", "/postings/{posting_id}/matches", owned=True),
]
OWNED = [c for c in CASES if c.owned]
LLM_ROUTES = {
    ("POST", "/postings/{posting_id}/extractions"),
    ("POST", "/profiles/from-text"),
    ("POST", "/postings/{posting_id}/matches"),
}


@pytest.fixture
def world(db: Session, client: TestClient) -> Iterator[World]:
    ada, ada_key = create_user_with_key(db, name="Ada")
    _, bob_key = create_user_with_key(db, name="Bob")
    posting = create_text_posting(db, ada, "Backend Engineer at Acme. Python required.")
    db.add(
        Extraction(
            posting_id=posting.id,
            status=ExtractionStatus.SUCCEEDED,
            data=REQUIREMENTS,
            prompt_version="extract_v2",
            model="fake",
        )
    )
    db.commit()
    profile = create_profile(db, ada, name="CV", profile=CandidateProfile.model_validate(PROFILE))
    create_match(db, None, ada, posting, profile, today=date(2026, 11, 28))
    # A model with no script: if any request below reached it, the test would fail.
    app = client.app
    fake = FakeLLMClient()
    app.dependency_overrides[get_llm_client] = lambda: fake  # type: ignore[attr-defined]
    app.dependency_overrides[get_optional_llm_client] = lambda: fake  # type: ignore[attr-defined]
    yield World({"X-API-Key": ada_key}, {"X-API-Key": bob_key}, posting.id, profile.id)


def _send(
    client: TestClient,
    case: Case,
    world: World,
    headers: dict[str, str],
    *,
    posting_id: uuid.UUID | None = None,
    profile_id: uuid.UUID | None = None,
) -> Any:
    kwargs = case.kwargs(world)
    if profile_id is not None and "params" in kwargs:
        kwargs["params"] = {**kwargs["params"], "profile_id": str(profile_id)}
    url = case.url(posting_id or world.posting_id, profile_id or world.profile_id)
    return client.request(case.method, url, headers=headers, **kwargs)


# --- the table is complete -----------------------------------------------------------------


def _routes() -> list[tuple[str, str, APIRoute]]:
    """(method, full path, route) for every documented API route. FastAPI 0.162 keeps included
    routers nested, so the public iter_route_contexts is used instead of app.routes."""
    return [
        (method, ctx.path, ctx.original_route)
        for ctx in iter_route_contexts(create_app().routes)
        if isinstance(ctx.original_route, APIRoute) and ctx.original_route.include_in_schema
        for method in ctx.methods or ()
    ]


def test_every_route_is_in_the_matrix() -> None:
    real = {(method, path) for method, path, _ in _routes()}

    assert real == {(c.method, c.path) for c in CASES} | PUBLIC


def _calls(dependant: Any) -> set[Any]:
    found = set()
    for dep in dependant.dependencies:
        found.add(dep.call)
        found |= _calls(dep)
    return found


def test_routes_that_can_reach_the_llm_pay_the_llm_rate() -> None:
    reaches_llm = set()
    pays_llm_rate = set()
    for method, path, route in _routes():
        calls = _calls(route.dependant)
        if calls & {get_llm_client, get_optional_llm_client}:
            reaches_llm.add((method, path))
        if charge_llm_request in calls:
            pays_llm_rate.add((method, path))

    assert reaches_llm == pays_llm_rate == LLM_ROUTES


# --- authentication ------------------------------------------------------------------------


@pytest.mark.parametrize("case", CASES, ids=lambda c: c.id)
@pytest.mark.parametrize(
    "headers", [{}, {"X-API-Key": "pl_not-a-key"}], ids=["no-key", "wrong-key"]
)
def test_every_route_needs_a_valid_key(
    client: TestClient, world: World, case: Case, headers: dict[str, str]
) -> None:
    response = _send(client, case, world, headers)

    assert response.status_code == 401, response.text


# The LLM routes are left out here: the owner's request would need a scripted model, and the
# feature tests (test_extraction, test_profiles, test_matches) cover them end to end.
@pytest.mark.parametrize(
    "case", [c for c in CASES if (c.method, c.path) not in LLM_ROUTES], ids=lambda c: c.id
)
def test_the_owner_can_use_every_route(client: TestClient, world: World, case: Case) -> None:
    response = _send(client, case, world, world.ada)

    assert response.status_code in (200, 201), response.text


# --- isolation -----------------------------------------------------------------------------


@pytest.mark.parametrize("case", OWNED, ids=lambda c: c.id)
def test_another_users_resources_look_exactly_like_missing_ones(
    client: TestClient, world: World, case: Case
) -> None:
    as_bob = _send(client, case, world, world.bob)
    missing = _send(
        client, case, world, world.bob, posting_id=uuid.uuid4(), profile_id=uuid.uuid4()
    )

    assert as_bob.status_code == missing.status_code == 404
    assert as_bob.json()["detail"] == missing.json()["detail"]


def test_a_match_with_another_users_profile_is_404(
    client: TestClient, db: Session, world: World
) -> None:
    bob = db.query(User).filter(User.name == "Bob").one()
    bobs_profile = create_profile(
        db, bob, name="Bob CV", profile=CandidateProfile.model_validate(PROFILE)
    )
    case = next(c for c in CASES if c.id == "POST /postings/{posting_id}/matches")

    response = _send(client, case, world, world.ada, profile_id=bobs_profile.id)

    assert response.status_code == 404


@pytest.mark.parametrize("path", ["/postings", "/profiles"])
def test_lists_show_only_the_callers_own_rows(client: TestClient, world: World, path: str) -> None:
    assert client.get(path, headers=world.ada).json()["total"] == 1
    assert client.get(path, headers=world.bob).json()["total"] == 0


# --- rate limiting -------------------------------------------------------------------------


@pytest.mark.parametrize("case", CASES, ids=lambda c: c.id)
def test_every_route_is_rate_limited(
    client: TestClient, db: Session, world: World, case: Case
) -> None:
    db.execute(update(ApiKey).values(rate_tokens=0, rate_updated_at=datetime.now(UTC)))
    db.commit()

    response = _send(client, case, world, world.ada)

    assert response.status_code == 429, response.text
    assert int(response.headers["retry-after"]) >= 1
