from collections.abc import Iterator
from urllib.parse import parse_qs, urlsplit

import httpx
import pytest
from fastapi.testclient import TestClient

from oauth2_demo.client.app import create_app
from oauth2_demo.client.config import ClientSettings
from oauth2_demo.client.pkce import challenge_for

SETTINGS = ClientSettings()


class FakeServers:
    """Stands in for Keycloak's token endpoint and for the notes API."""

    def __init__(self) -> None:
        self.token_requests: list[dict[str, str]] = []
        self.token_reply = httpx.Response(
            200, json={"access_token": "the-token", "expires_in": 300, "scope": "notes:read"}
        )
        self.notes_reply = httpx.Response(200, json=[{"title": "A note"}])

    def __call__(self, request: httpx.Request) -> httpx.Response:
        if str(request.url) == SETTINGS.token_endpoint:
            form = parse_qs(request.content.decode())
            self.token_requests.append({name: values[0] for name, values in form.items()})
            return self.token_reply
        assert request.headers["authorization"] == "Bearer the-token"
        return self.notes_reply


@pytest.fixture
def servers() -> FakeServers:
    return FakeServers()


@pytest.fixture
def browser(servers: FakeServers) -> Iterator[TestClient]:
    http = httpx.AsyncClient(transport=httpx.MockTransport(servers))
    with TestClient(create_app(SETTINGS, http), follow_redirects=False) as client:
        yield client


def start_login(browser: TestClient) -> dict[str, str]:
    location = browser.get("/login").headers["location"]
    return {name: values[0] for name, values in parse_qs(urlsplit(location).query).items()}


def callback(browser: TestClient, **params: str) -> httpx.Response:
    return browser.get("/callback", params=params)  # pyright: ignore[reportReturnType]


def test_login_redirects_with_an_s256_challenge_and_state(browser: TestClient) -> None:
    query = start_login(browser)

    assert query["response_type"] == "code"
    assert query["code_challenge_method"] == "S256"
    assert query["scope"] == "notes:read"
    assert len(query["code_challenge"]) == 43
    assert query["state"]
    assert "code_verifier" not in query


def test_the_session_cookie_is_hidden_from_scripts(browser: TestClient) -> None:
    cookie = browser.get("/login").headers["set-cookie"].lower()

    assert "httponly" in cookie
    assert "samesite=lax" in cookie


def test_callback_sends_the_verifier_that_matches_the_challenge(
    browser: TestClient, servers: FakeServers
) -> None:
    query = start_login(browser)

    response = callback(browser, code="the-code", state=query["state"])

    assert response.status_code == 303
    [token_request] = servers.token_requests
    assert token_request["code"] == "the-code"
    assert challenge_for(token_request["code_verifier"]) == query["code_challenge"]


def test_the_token_never_reaches_the_browser(browser: TestClient) -> None:
    query = start_login(browser)
    response = callback(browser, code="the-code", state=query["state"])

    assert "the-token" not in str(response.headers) + response.text
    assert browser.get("/notes").json() == [{"title": "A note"}]


def test_the_session_id_changes_on_sign_in(browser: TestClient) -> None:
    query = start_login(browser)
    before = browser.cookies["notes_session"]

    callback(browser, code="the-code", state=query["state"])

    assert browser.cookies["notes_session"] != before


@pytest.mark.parametrize(
    "params",
    [
        pytest.param({"code": "c"}, id="missing-state"),
        pytest.param({"code": "c", "state": "forged"}, id="unknown-state"),
    ],
)
def test_callback_without_a_known_state_never_exchanges_the_code(
    browser: TestClient, servers: FakeServers, params: dict[str, str]
) -> None:
    start_login(browser)

    assert callback(browser, **params).status_code == 400
    assert servers.token_requests == []


def test_a_replayed_callback_is_rejected(browser: TestClient, servers: FakeServers) -> None:
    query = start_login(browser)
    callback(browser, code="the-code", state=query["state"])

    assert callback(browser, code="the-code", state=query["state"]).status_code == 400
    assert len(servers.token_requests) == 1


@pytest.mark.parametrize(
    "params",
    [
        pytest.param({"error": "access_denied"}, id="denied"),
        pytest.param({}, id="no-code"),
    ],
)
def test_callback_without_a_usable_code_is_rejected(
    browser: TestClient, servers: FakeServers, params: dict[str, str]
) -> None:
    query = start_login(browser)

    assert callback(browser, state=query["state"], **params).status_code == 400
    assert servers.token_requests == []


@pytest.mark.parametrize(
    ("reply", "status"),
    [
        pytest.param(httpx.Response(400, json={"error": "invalid_grant"}), 400, id="refused"),
        pytest.param(httpx.Response(500, text="boom"), 502, id="broken"),
        pytest.param(httpx.Response(200, json={}), 502, id="no-token"),
    ],
)
def test_a_failed_exchange_does_not_sign_in(
    browser: TestClient, servers: FakeServers, reply: httpx.Response, status: int
) -> None:
    servers.token_reply = reply
    query = start_login(browser)

    assert callback(browser, code="c", state=query["state"]).status_code == status
    assert browser.get("/notes").status_code == 401


def test_notes_require_signing_in(browser: TestClient) -> None:
    assert browser.get("/notes").status_code == 401
