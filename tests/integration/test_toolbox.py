import json
import uuid
from collections.abc import Sequence
from typing import Any

import pytest
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.db.models import EMBEDDING_DIM, Chunk, Posting, PostingSource, Profile, SkillAlias, User
from app.llm.toolbox import extraction_tools, matching_tools
from app.llm.tools import ToolContext, ToolRegistry
from app.llm.types import ToolCall
from app.services.api_keys import create_user_with_key
from app.services.similarity import search_similar_postings
from app.services.skills import normalize_skills
from tests.fakes import FakeLLMClient


def vec(**axes: float) -> list[float]:
    """A vector with chosen components, e.g. vec(a0=1.0, a7=0.2)."""
    v = [0.0] * EMBEDDING_DIM
    for name, value in axes.items():
        v[int(name.removeprefix("a"))] = value
    return v


@pytest.fixture
def ada(db: Session) -> User:
    return create_user_with_key(db, name="Ada")[0]


@pytest.fixture
def bob(db: Session) -> User:
    return create_user_with_key(db, name="Bob")[0]


def _posting(db: Session, owner: User, chunks: Sequence[tuple[str, list[float]]]) -> Posting:
    posting = Posting(user_id=owner.id, source=PostingSource.TEXT, raw_text=chunks[0][0])
    posting.chunks = [
        Chunk(chunk_index=i, content=content, embedding=embedding, embedding_model="test")
        for i, (content, embedding) in enumerate(chunks)
    ]
    db.add(posting)
    db.flush()
    return posting


def _run(registry: ToolRegistry, ctx: ToolContext, name: str, args: dict[str, Any]) -> Any:
    result = registry.execute(ToolCall(id="c1", name=name, arguments=json.dumps(args)), ctx)
    return json.loads(result.content)


# --- skill aliases -------------------------------------------------------------------------


@pytest.fixture
def aliases(db: Session) -> None:
    db.add_all(
        [
            SkillAlias(alias="postgres", canonical="PostgreSQL"),
            SkillAlias(alias="pg", canonical="PostgreSQL"),
            SkillAlias(alias="k8s", canonical="Kubernetes"),
            SkillAlias(alias="node", canonical="Node.js"),
        ]
    )
    db.flush()


@pytest.mark.usefixtures("aliases")
def test_normalize_skills(db: Session) -> None:
    assert normalize_skills(db, ["Postgres", " K8S ", "postgresql", "Node.JS", "Rust", "  "]) == {
        "Postgres": "PostgreSQL",  # alias, any case
        " K8S ": "Kubernetes",  # surrounding spaces ignored
        "postgresql": "PostgreSQL",  # already canonical
        "Node.JS": "Node.js",
        "Rust": None,  # unknown: the caller keeps it as written
    }
    assert normalize_skills(db, []) == {}


@pytest.mark.usefixtures("aliases")
def test_lookup_skill_aliases_tool(db: Session, ada: User) -> None:
    ctx = ToolContext(db=db, user=ada, llm=FakeLLMClient())

    body = _run(extraction_tools(), ctx, "lookup_skill_aliases", {"names": ["pg", "Go"]})

    assert body == {
        "skills": [{"name": "pg", "canonical": "PostgreSQL"}, {"name": "Go", "canonical": None}]
    }


# --- similar postings ----------------------------------------------------------------------


def test_search_returns_own_postings_nearest_first_one_per_posting(
    db: Session, ada: User, bob: User
) -> None:
    near = _posting(
        db, ada, [("Python backend", vec(a0=1.0, a1=0.1)), ("Also Python", vec(a0=1.0))]
    )
    far = _posting(db, ada, [("Frontend React", vec(a0=0.3, a2=1.0))])
    _posting(db, bob, [("Bob's identical posting", vec(a0=1.0))])

    hits = search_similar_postings(db, ada, vec(a0=1.0), limit=5)

    assert [h.posting_id for h in hits] == [near.id, far.id]  # Bob's never appears
    assert hits[0].snippet == "Also Python"  # the best chunk of that posting
    assert hits[0].similarity == pytest.approx(1.0)
    assert 0 < hits[1].similarity < hits[0].similarity


def test_search_excludes_the_posting_being_extracted(db: Session, ada: User) -> None:
    current = _posting(db, ada, [("This posting", vec(a0=1.0))])
    other = _posting(db, ada, [("Another posting", vec(a0=0.9, a1=0.1))])

    hits = search_similar_postings(db, ada, vec(a0=1.0), limit=5, exclude_posting_id=current.id)

    assert [h.posting_id for h in hits] == [other.id]


def test_search_still_finds_own_postings_when_others_crowd_the_index(
    db: Session, ada: User, bob: User
) -> None:
    """ADR-004: HNSW filters *after* the index scan. All of Bob's chunks are nearer to the query
    than any of Ada's, so a plain HNSW scan, which stops after ef_search candidates, sees only
    Bob's rows and returns nothing for Ada. The iterative scan keeps going until Ada's rows turn up.

    The setup is scaled down so it runs in a test: ef_search 5 instead of 40, and 10 of Bob's
    chunks instead of thousands. Keep the graph this small: with dozens of near-identical vectors,
    HNSW prunes the links to Ada's distant nodes and they become unreachable for any scan.
    """
    _posting(db, bob, [(f"Bob {i}", vec(a0=1.0, **{f"a{10 + i}": 0.05})) for i in range(10)])
    adas = [
        _posting(db, ada, [(f"Ada {k}", vec(a0=0.5, **{f"a{200 + k}": 0.8}))]) for k in range(3)
    ]
    # On a table this small Postgres would sort all rows exactly instead of using the index.
    db.execute(text("SET LOCAL enable_seqscan = off"))
    db.execute(text("SET LOCAL enable_sort = off"))
    db.execute(text("SET LOCAL hnsw.ef_search = 5"))

    db.execute(text("SET LOCAL hnsw.iterative_scan = off"))
    plain = db.execute(
        text(
            "SELECT p.id FROM chunks c JOIN postings p ON p.id = c.posting_id "
            "WHERE p.user_id = :user ORDER BY c.embedding <=> CAST(:q AS vector) LIMIT 3"
        ),
        {"user": ada.id, "q": str(vec(a0=1.0))},
    ).all()
    hits = search_similar_postings(db, ada, vec(a0=1.0), limit=3)

    assert plain == []  # the failure mode, shown
    assert {h.posting_id for h in hits} == {p.id for p in adas}  # fixed by the iterative scan


def test_search_similar_postings_tool_embeds_the_query(db: Session, ada: User) -> None:
    target = _posting(db, ada, [("Data engineer, dbt and Airflow", vec(a5=1.0))])
    llm = FakeLLMClient(embeddings={"data engineering": vec(a5=1.0)})
    ctx = ToolContext(db=db, user=ada, llm=llm)

    body = _run(
        extraction_tools(),
        ctx,
        "search_similar_postings",
        {"query": "data engineering", "limit": 2},
    )

    assert llm.embed_requests == [["data engineering"]]
    assert body["postings"][0]["posting_id"] == str(target.id)
    assert body["postings"][0]["snippet"] == "Data engineer, dbt and Airflow"


def test_search_with_no_postings_returns_an_empty_list(db: Session, ada: User) -> None:
    ctx = ToolContext(db=db, user=ada, llm=FakeLLMClient())

    assert _run(extraction_tools(), ctx, "search_similar_postings", {"query": "x", "limit": 3}) == {
        "postings": []
    }


# --- profile sections ----------------------------------------------------------------------


def _profile(db: Session, owner: User) -> Profile:
    profile = Profile(
        user_id=owner.id,
        name="Main CV",
        data={"skills": ["Python", "FastAPI"], "languages": [{"name": "English", "level": "C1"}]},
    )
    db.add(profile)
    db.flush()
    return profile


def test_get_profile_section_reads_the_context_profile(db: Session, ada: User) -> None:
    profile = _profile(db, ada)
    ctx = ToolContext(db=db, user=ada, llm=FakeLLMClient(), profile_id=profile.id)

    assert _run(matching_tools(), ctx, "get_profile_section", {"section": "skills"}) == {
        "section": "skills",
        "content": ["Python", "FastAPI"],
    }
    assert _run(matching_tools(), ctx, "get_profile_section", {"section": "education"}) == {
        "section": "education",
        "content": None,
    }


def test_get_profile_section_cannot_read_another_users_profile(
    db: Session, ada: User, bob: User
) -> None:
    bobs = _profile(db, bob)
    ctx = ToolContext(db=db, user=ada, llm=FakeLLMClient(), profile_id=bobs.id)

    body = _run(matching_tools(), ctx, "get_profile_section", {"section": "skills"})

    assert body == {"error": "The candidate profile was not found."}


def test_get_profile_section_without_a_profile_in_context(db: Session, ada: User) -> None:
    ctx = ToolContext(db=db, user=ada, llm=FakeLLMClient(), profile_id=None)

    body = _run(matching_tools(), ctx, "get_profile_section", {"section": "skills"})

    assert body == {"error": "No candidate profile is available for this task."}


def test_unknown_profile_id_is_not_found(db: Session, ada: User) -> None:
    ctx = ToolContext(db=db, user=ada, llm=FakeLLMClient(), profile_id=uuid.uuid4())

    body = _run(matching_tools(), ctx, "get_profile_section", {"section": "skills"})

    assert body == {"error": "The candidate profile was not found."}
