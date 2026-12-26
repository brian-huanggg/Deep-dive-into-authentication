"""Exchanges an authorization code for tokens (RFC 6749 §4.1.3, RFC 7636 §4.5)."""

import httpx
from pydantic import BaseModel, ValidationError

from oauth2_demo.client.config import ClientSettings


class TokenResponse(BaseModel):
    access_token: str
    expires_in: int
    scope: str = ""


class TokenExchangeError(Exception):
    """`error` is the OAuth error code, or None if the server gave no usable answer."""

    def __init__(self, error: str | None) -> None:
        super().__init__(error or "no usable response from the token endpoint")
        self.error = error


class _ErrorResponse(BaseModel):
    error: str


class TokenClient:
    def __init__(self, settings: ClientSettings, http: httpx.AsyncClient) -> None:
        self._settings = settings
        self._http = http

    async def exchange(self, code: str, verifier: str) -> TokenResponse:
        try:
            response = await self._http.post(
                self._settings.token_endpoint,
                data={
                    "grant_type": "authorization_code",
                    "client_id": self._settings.client_id,
                    "redirect_uri": self._settings.redirect_uri,
                    "code": code,
                    "code_verifier": verifier,
                },
            )
            if response.is_success:
                return TokenResponse.model_validate_json(response.content)
            raise TokenExchangeError(_ErrorResponse.model_validate_json(response.content).error)
        except (httpx.TransportError, ValidationError) as error:
            raise TokenExchangeError(None) from error
