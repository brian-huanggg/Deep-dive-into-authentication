from dataclasses import dataclass
from typing import Annotated, Any
from urllib.parse import urlencode

import httpx
from fastapi import APIRouter, Cookie, Depends, HTTPException, Request, status
from fastapi.responses import RedirectResponse

from oauth2_demo.client.config import ClientSettings
from oauth2_demo.client.flow_store import FlowStore
from oauth2_demo.client.pkce import challenge_for
from oauth2_demo.client.session_store import SessionStore, new_session_id
from oauth2_demo.client.token_client import TokenClient, TokenExchangeError

SESSION_COOKIE = "notes_session"

router = APIRouter()


@dataclass(frozen=True)
class Services:
    settings: ClientSettings
    http: httpx.AsyncClient
    flows: FlowStore
    sessions: SessionStore
    tokens: TokenClient


def _services(request: Request) -> Services:
    return request.app.state.services


ServicesDep = Annotated[Services, Depends(_services)]
SessionId = Annotated[str | None, Cookie(alias=SESSION_COOKIE)]


@router.get("/login")
def login(services: ServicesDep, session_id: SessionId = None) -> RedirectResponse:
    settings = services.settings
    session_id = session_id or new_session_id()
    flow = services.flows.start(session_id)
    query = urlencode(
        {
            "response_type": "code",
            "client_id": settings.client_id,
            "redirect_uri": settings.redirect_uri,
            "scope": settings.scope,
            "state": flow.state,
            "code_challenge": challenge_for(flow.verifier),
            "code_challenge_method": "S256",
        }
    )
    response = RedirectResponse(f"{settings.authorization_endpoint}?{query}", status.HTTP_302_FOUND)
    _set_session_cookie(response, settings, session_id)
    return response


@router.get("/callback")
async def callback(
    services: ServicesDep,
    session_id: SessionId = None,
    state: str | None = None,
    code: str | None = None,
    error: str | None = None,
) -> RedirectResponse:
    verifier = services.flows.consume(state, session_id) if state and session_id else None
    if verifier is None:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Unknown or expired sign-in attempt")
    if error or not code:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Authorization was not granted")

    try:
        token = await services.tokens.exchange(code, verifier)
    except TokenExchangeError as failure:
        if failure.error is None:
            raise HTTPException(status.HTTP_502_BAD_GATEWAY) from failure
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "The code was refused") from failure

    # A new id on sign-in, so an id planted beforehand is worthless.
    signed_in_id = new_session_id()
    services.sessions.save(signed_in_id, token.access_token, token.expires_in)
    response = RedirectResponse("/notes", status.HTTP_303_SEE_OTHER)
    _set_session_cookie(response, services.settings, signed_in_id)
    return response


@router.get("/notes")
async def notes(services: ServicesDep, session_id: SessionId = None) -> Any:
    access_token = services.sessions.access_token(session_id) if session_id else None
    if access_token is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Sign in at /login")

    try:
        response = await services.http.get(
            f"{services.settings.api_url}/api/notes",
            headers={"Authorization": f"Bearer {access_token}"},
        )
    except httpx.TransportError as failure:
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, "The notes API is down") from failure
    if not response.is_success:
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, "The notes API refused the request")
    return response.json()


def _set_session_cookie(
    response: RedirectResponse, settings: ClientSettings, session_id: str
) -> None:
    response.set_cookie(
        SESSION_COOKIE,
        session_id,
        httponly=True,
        samesite="lax",  # "strict" would drop the cookie on the redirect back from Keycloak
        secure=settings.secure_cookies,
    )
