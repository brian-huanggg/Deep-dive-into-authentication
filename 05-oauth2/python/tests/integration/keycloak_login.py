"""Plays the user's part: signs in on Keycloak's login page without a browser."""

import html
import re
from http import HTTPStatus

import httpx

USERNAME = "alice"
PASSWORD = "alice-test-only"  # test user defined in keycloak/realm.json


def sign_in(authorization_url: str) -> str:
    """Submit the login form and return the callback URL Keycloak redirects to."""
    with httpx.Client() as browser:
        page = browser.get(authorization_url)
        page.raise_for_status()
        action = re.search(r'<form[^>]*id="kc-form-login"[^>]*action="([^"]+)"', page.text)
        if action is None:
            raise AssertionError(f"Keycloak did not show a login form: {page.status_code}")

        # Keycloak marks its cookies Secure, which the cookie jar will not send over
        # plain HTTP. Browsers make an exception for localhost, so do the same here.
        cookies = "; ".join(f"{name}={value}" for name, value in page.cookies.items())
        response = browser.post(
            html.unescape(action.group(1)),
            data={"username": USERNAME, "password": PASSWORD},
            headers={"Cookie": cookies},
        )

    if response.status_code != HTTPStatus.FOUND:
        raise AssertionError(f"Sign-in failed: {response.status_code}")
    return response.headers["location"]
