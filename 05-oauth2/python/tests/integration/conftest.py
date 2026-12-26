"""Runs the client and the API on real ports against the Keycloak in keycloak/."""

import threading
import time
from collections.abc import Iterator

import httpx
import pytest
import uvicorn
from fastapi import FastAPI

from oauth2_demo.api.app import create_app as create_api
from oauth2_demo.api.config import ApiSettings
from oauth2_demo.client.app import create_app as create_client
from oauth2_demo.client.config import ClientSettings

STARTUP_TIMEOUT_SECONDS = 90


def _wait_for_keycloak(issuer: str) -> None:
    deadline = time.monotonic() + STARTUP_TIMEOUT_SECONDS
    url = f"{issuer}/.well-known/openid-configuration"
    while time.monotonic() < deadline:
        try:
            if httpx.get(url, timeout=2).is_success:
                return
        except httpx.TransportError:
            pass
        time.sleep(1)
    pytest.fail(f"Keycloak is not reachable at {issuer}. Start it: see README.md.")


def _serve(app: FastAPI, port: int) -> Iterator[None]:
    server = uvicorn.Server(uvicorn.Config(app, host="127.0.0.1", port=port, log_level="warning"))
    thread = threading.Thread(target=server.run, daemon=True)
    thread.start()
    deadline = time.monotonic() + 10
    while not server.started:
        if not thread.is_alive() or time.monotonic() > deadline:
            pytest.fail(f"Could not listen on port {port}. Is something else using it?")
        time.sleep(0.05)
    yield
    server.should_exit = True
    thread.join(timeout=10)


@pytest.fixture(scope="session")
def client_settings() -> ClientSettings:
    settings = ClientSettings()
    _wait_for_keycloak(settings.issuer)
    return settings


@pytest.fixture(scope="session")
def api_url(client_settings: ClientSettings) -> Iterator[str]:
    for _ in _serve(create_api(ApiSettings()), 8001):
        yield client_settings.api_url


@pytest.fixture(scope="session")
def client_url(client_settings: ClientSettings, api_url: str) -> Iterator[str]:
    for _ in _serve(create_client(client_settings), 8000):
        yield "http://localhost:8000"


@pytest.fixture
def browser(client_url: str) -> Iterator[httpx.Client]:
    """The user's browser, holding the client's session cookie."""
    with httpx.Client(base_url=client_url) as client:
        yield client
