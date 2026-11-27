"""The tools the model can call, and which tool loops get which tools.

Every tool is read-only and works on the current user's data only (see ToolContext), so a
posting that tries a prompt injection can at most make the model read the user's own data.
"""

import uuid

from pydantic import BaseModel, Field, JsonValue

from app.core.errors import NotFoundError
from app.db.models import LLMCallPurpose
from app.llm.tools import Tool, ToolArgs, ToolContext, ToolFailure, ToolRegistry
from app.llm.types import CallMeta
from app.services.profiles import ProfileSection, get_profile
from app.services.similarity import search_similar_postings
from app.services.skills import normalize_skills

# --- lookup_skill_aliases ------------------------------------------------------------------


class LookupSkillAliasesArgs(ToolArgs):
    # A list, not one name per call: one round trip for all of a posting's skills (latency, see
    # ADR-008). The spec's lookup_skill_alias(name) becomes lookup_skill_aliases(names).
    names: list[str] = Field(
        min_length=1,
        max_length=50,
        description="Skill names exactly as written in the posting, e.g. ['Postgres', 'k8s'].",
    )


class SkillAlias(BaseModel):
    name: str
    canonical: str | None


class LookupSkillAliasesResult(BaseModel):
    skills: list[SkillAlias]


def _lookup_skill_aliases(
    args: LookupSkillAliasesArgs, ctx: ToolContext
) -> LookupSkillAliasesResult:
    canonical = normalize_skills(ctx.db, args.names)
    return LookupSkillAliasesResult(
        skills=[SkillAlias(name=name, canonical=canonical.get(name)) for name in args.names]
    )


LOOKUP_SKILL_ALIASES = Tool(
    name="lookup_skill_aliases",
    description=(
        "Normalize skill names to their canonical form, e.g. 'Postgres' -> 'PostgreSQL', "
        "'k8s' -> 'Kubernetes'. Look up every skill in one call. When canonical is null the "
        "skill is unknown: keep it as written."
    ),
    args_model=LookupSkillAliasesArgs,
    handler=_lookup_skill_aliases,
)


# --- search_similar_postings ---------------------------------------------------------------


class SearchSimilarPostingsArgs(ToolArgs):
    query: str = Field(
        min_length=1,
        max_length=500,
        description="What to look for, e.g. 'backend engineer Python FastAPI remote'.",
    )
    limit: int = Field(ge=1, le=5, description="How many postings to return, 1 to 5.")


class SimilarPostingOut(BaseModel):
    posting_id: uuid.UUID
    snippet: str
    similarity: float


class SearchSimilarPostingsResult(BaseModel):
    postings: list[SimilarPostingOut]


def _search_similar_postings(
    args: SearchSimilarPostingsArgs, ctx: ToolContext
) -> SearchSimilarPostingsResult:
    embedding = ctx.llm.embed(
        [args.query], meta=CallMeta(purpose=LLMCallPurpose.EMBED, user_id=ctx.user.id)
    )
    hits = search_similar_postings(
        ctx.db,
        ctx.user,
        embedding.vectors[0],
        limit=args.limit,
        exclude_posting_id=ctx.posting_id,  # never "find" the posting being extracted
    )
    return SearchSimilarPostingsResult(
        postings=[
            SimilarPostingOut(posting_id=h.posting_id, snippet=h.snippet, similarity=h.similarity)
            for h in hits
        ]
    )


SEARCH_SIMILAR_POSTINGS = Tool(
    name="search_similar_postings",
    description=(
        "Find the user's earlier postings that are most similar to a query. Useful to see how "
        "similar roles were described. Returns a snippet of each and a similarity from 0 to 1."
    ),
    args_model=SearchSimilarPostingsArgs,
    handler=_search_similar_postings,
)


# --- get_profile_section -------------------------------------------------------------------


class GetProfileSectionArgs(ToolArgs):
    section: ProfileSection = Field(description="Which part of the candidate profile to read.")


class ProfileSectionResult(BaseModel):
    section: ProfileSection
    content: JsonValue  # null when the profile has no such section


def _get_profile_section(args: GetProfileSectionArgs, ctx: ToolContext) -> ProfileSectionResult:
    if ctx.profile_id is None:
        raise ToolFailure("No candidate profile is available for this task.")
    try:
        profile = get_profile(ctx.db, ctx.user, ctx.profile_id)
    except NotFoundError:
        raise ToolFailure("The candidate profile was not found.") from None
    return ProfileSectionResult(section=args.section, content=profile.data.get(args.section))


GET_PROFILE_SECTION = Tool(
    name="get_profile_section",
    description="Read one section of the candidate profile that the posting is matched against.",
    args_model=GetProfileSectionArgs,
    handler=_get_profile_section,
)


# --- which loop gets which tools -----------------------------------------------------------


def extraction_tools() -> ToolRegistry:
    return ToolRegistry([LOOKUP_SKILL_ALIASES, SEARCH_SIMILAR_POSTINGS])


def matching_tools() -> ToolRegistry:
    return ToolRegistry([LOOKUP_SKILL_ALIASES, GET_PROFILE_SECTION])
