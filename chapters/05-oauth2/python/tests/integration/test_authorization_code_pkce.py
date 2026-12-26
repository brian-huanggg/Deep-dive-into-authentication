"""Step definitions for features/authorization-code-pkce.feature."""

import asyncio
from dataclasses import dataclass
from urllib.parse import parse_qs, urlencode, urlsplit

import httpx
from keycloak_login import sign_in
from pytest_bdd import given, parsers, scenarios, then, when

from oauth2_demo.client.config import ClientSettings
from oauth2_demo.client.pkce import challenge_for, generate_verifier
from oauth2_demo.client.token_client import TokenClient, TokenExchangeError, TokenResponse

scenarios("authorization-code-pkce.feature")


@dataclass(frozen=True)
class IssuedCode:
    code: str
    verifier: str


def _exchange(settings: ClientSettings, code: str, verifier: str) -> TokenResponse:
    async def run() -> TokenResponse:
        async with httpx.AsyncClient() as http:
            return await TokenClient(settings, http).exchange(code, verifier)

    return asyncio.run(run())


def _authorize(settings: ClientSettings, scope: str | None) -> IssuedCode:
    """Get a code straight from Keycloak, keeping the verifier for the test."""
    verifier = generate_verifier()
    params = {
        "response_type": "code",
        "client_id": settings.client_id,
        "redirect_uri": settings.redirect_uri,
        "state": "test-state",
        "code_challenge": challenge_for(verifier),
        "code_challenge_method": "S256",
    }
    if scope:
        params["scope"] = scope
    query = urlencode(params)
    callback = sign_in(f"{settings.authorization_endpoint}?{query}")
    return IssuedCode(parse_qs(urlsplit(callback).query)["code"][0], verifier)


@given("a user who has signed in through the client")
def signed_in(browser: httpx.Client) -> None:
    login = browser.get("/login")
    callback = sign_in(login.headers["location"])
    assert browser.get(callback).status_code == httpx.codes.SEE_OTHER


@when("the client asks for the user's notes", target_fixture="response")
def ask_for_notes(browser: httpx.Client) -> httpx.Response:
    return browser.get("/notes")


@then("the notes are returned")
def notes_returned(response: httpx.Response) -> None:
    assert response.status_code == httpx.codes.OK
    assert [note["title"] for note in response.json()] == ["Read RFC 7636", "Try PKCE"]


@given("an authorization code issued to the client", target_fixture="issued")
def issued_code(client_settings: ClientSettings) -> IssuedCode:
    return _authorize(client_settings, client_settings.scope)


@given("an authorization code that has already been exchanged", target_fixture="issued")
def exchanged_code(client_settings: ClientSettings) -> IssuedCode:
    issued = _authorize(client_settings, client_settings.scope)
    _exchange(client_settings, issued.code, issued.verifier)
    return issued


@when("the code is exchanged with a different verifier", target_fixture="exchange_error")
def exchange_wrong_verifier(client_settings: ClientSettings, issued: IssuedCode) -> str:
    return _exchange_error(client_settings, issued.code, generate_verifier())


@when("the code is exchanged again", target_fixture="exchange_error")
def exchange_again(client_settings: ClientSettings, issued: IssuedCode) -> str:
    return _exchange_error(client_settings, issued.code, issued.verifier)


def _exchange_error(settings: ClientSettings, code: str, verifier: str) -> str:
    try:
        _exchange(settings, code, verifier)
    except TokenExchangeError as error:
        return str(error.error)
    raise AssertionError("The exchange was accepted")


@then(parsers.parse('the exchange is rejected with error "{expected}"'))
def exchange_rejected(exchange_error: str, expected: str) -> None:
    assert exchange_error == expected


@given("a user who has not started signing in")
def not_signing_in(browser: httpx.Client) -> None:
    assert not browser.cookies


@when("a callback arrives with an unknown state", target_fixture="response")
def unknown_callback(browser: httpx.Client) -> httpx.Response:
    return browser.get("/callback", params={"code": "attacker-code", "state": "unknown"})


@then("the sign-in is rejected")
def sign_in_rejected(response: httpx.Response, browser: httpx.Client) -> None:
    assert response.status_code == httpx.codes.BAD_REQUEST
    assert browser.get("/notes").status_code == httpx.codes.UNAUTHORIZED


@given(
    parsers.parse('an access token without the scope "{scope}"'),
    target_fixture="access_token",
)
def token_without_scope(client_settings: ClientSettings, scope: str) -> str:
    issued = _authorize(client_settings, scope=None)
    token = _exchange(client_settings, issued.code, issued.verifier)
    assert scope not in token.scope.split()
    return token.access_token


@when("the notes are requested with that token", target_fixture="response")
def request_notes(api_url: str, access_token: str) -> httpx.Response:
    return httpx.get(f"{api_url}/api/notes", headers={"Authorization": f"Bearer {access_token}"})


@then("the request is refused as forbidden")
def forbidden(response: httpx.Response) -> None:
    assert response.status_code == httpx.codes.FORBIDDEN
