from collections.abc import Iterator
from datetime import UTC, datetime, timedelta
from typing import Any

import jwt
import pytest
from cryptography.hazmat.primitives.asymmetric import rsa
from fastapi.testclient import TestClient
from jwt import PyJWKClientConnectionError

from oauth2_demo.api.app import create_app
from oauth2_demo.api.config import ApiSettings

SIGNING_KEY = rsa.generate_private_key(public_exponent=65537, key_size=2048)
OTHER_KEY = rsa.generate_private_key(public_exponent=65537, key_size=2048)
SETTINGS = ApiSettings()


def make_token(
    key: rsa.RSAPrivateKey = SIGNING_KEY, without: str | None = None, **overrides: Any
) -> str:
    claims: dict[str, Any] = {
        "iss": SETTINGS.issuer,
        "aud": SETTINGS.audience,
        "sub": "user-1",
        "exp": datetime.now(UTC) + timedelta(minutes=5),
        "scope": "notes:read",
        **overrides,
    }
    if without:
        del claims[without]
    return jwt.encode(claims, key, algorithm="RS256")


@pytest.fixture
def api() -> Iterator[TestClient]:
    app = create_app(SETTINGS, key_resolver=lambda _token: SIGNING_KEY.public_key())
    with TestClient(app) as client:
        yield client


def get_notes(api: TestClient, token: str) -> int:
    return api.get("/api/notes", headers={"Authorization": f"Bearer {token}"}).status_code


def test_a_valid_token_reads_the_notes(api: TestClient) -> None:
    assert get_notes(api, make_token()) == 200


def test_a_request_without_a_token_is_unauthorized(api: TestClient) -> None:
    response = api.get("/api/notes")

    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Bearer"


@pytest.mark.parametrize(
    "token",
    [
        pytest.param("not-a-jwt", id="malformed"),
        pytest.param(make_token(key=OTHER_KEY), id="bad-signature"),
        pytest.param(make_token(iss="http://evil.example"), id="wrong-issuer"),
        pytest.param(make_token(aud="other-api"), id="wrong-audience"),
        pytest.param(make_token(exp=datetime.now(UTC) - timedelta(minutes=1)), id="expired"),
        pytest.param(make_token(without="exp"), id="no-expiry"),
        pytest.param(make_token(without="sub"), id="no-subject"),
        pytest.param(jwt.encode({"sub": "user-1"}, "", algorithm="none"), id="unsigned"),
    ],
)
def test_an_invalid_token_is_unauthorized(api: TestClient, token: str) -> None:
    assert get_notes(api, token) == 401


@pytest.mark.parametrize("scope", ["", "notes:write", "notes:read-all"])
def test_a_token_without_the_scope_is_forbidden(api: TestClient, scope: str) -> None:
    assert get_notes(api, make_token(scope=scope)) == 403


def test_unreachable_signing_keys_are_reported_as_unavailable() -> None:
    def unreachable(_token: str) -> rsa.RSAPublicKey:
        raise PyJWKClientConnectionError("down")

    with TestClient(create_app(SETTINGS, key_resolver=unreachable)) as client:
        assert get_notes(client, make_token()) == 503
