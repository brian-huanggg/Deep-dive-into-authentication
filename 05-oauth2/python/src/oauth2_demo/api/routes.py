from typing import Annotated

from fastapi import APIRouter, Depends
from pydantic import BaseModel

from oauth2_demo.api.dependencies import require_scope
from oauth2_demo.api.verifier import AccessToken

router = APIRouter(prefix="/api")


class Note(BaseModel):
    title: str
    owner: str


@router.get("/notes")
def list_notes(token: Annotated[AccessToken, Depends(require_scope("notes:read"))]) -> list[Note]:
    # Sample data; `owner` shows that the API knows who the token was issued for.
    return [Note(title=title, owner=token.subject) for title in ("Read RFC 7636", "Try PKCE")]
