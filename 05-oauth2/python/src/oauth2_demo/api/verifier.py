"""Turns an access token into trusted claims, or refuses it."""

from collections.abc import Callable
from dataclasses import dataclass

import jwt
from cryptography.hazmat.primitives.asymmetric.rsa import RSAPublicKey

# Given a token, return the public key that should have signed it.
KeyResolver = Callable[[str], RSAPublicKey]


class InvalidTokenError(Exception):
    pass


class KeysUnavailableError(Exception):
    pass


@dataclass(frozen=True)
class AccessToken:
    subject: str
    scopes: frozenset[str]


class TokenVerifier:
    def __init__(self, issuer: str, audience: str, key_resolver: KeyResolver) -> None:
        self._issuer = issuer
        self._audience = audience
        self._key_resolver = key_resolver

    def verify(self, token: str) -> AccessToken:
        try:
            claims = jwt.decode(
                token,
                self._key_resolver(token),
                algorithms=["RS256"],  # never taken from the token's own header
                issuer=self._issuer,
                audience=self._audience,
                options={"require": ["exp", "iss", "aud", "sub"]},
            )
        except jwt.PyJWKClientConnectionError as error:
            raise KeysUnavailableError from error
        except jwt.PyJWTError as error:
            raise InvalidTokenError from error
        return AccessToken(
            subject=str(claims["sub"]),
            scopes=frozenset(str(claims.get("scope", "")).split()),
        )
