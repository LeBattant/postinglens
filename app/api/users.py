import uuid

from fastapi import APIRouter
from pydantic import BaseModel

from app.api.deps import CurrentUser
from app.core.errors import problem_responses

router = APIRouter(tags=["users"], responses=problem_responses(401, 429))


class MeResponse(BaseModel):
    id: uuid.UUID
    name: str


@router.get("/me")
def read_me(user: CurrentUser) -> MeResponse:
    """The user that owns the API key. Handy to check that a key works."""
    return MeResponse(id=user.id, name=user.name)
