from collections.abc import Callable
from typing import Annotated

from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from oauth2_demo.api.verifier import (
    AccessToken,
    InvalidTokenError,
    KeysUnavailableError,
    TokenVerifier,
)

_bearer = HTTPBearer(auto_error=False)


def _token_verifier(request: Request) -> TokenVerifier:
    return request.app.state.token_verifier


def _access_token(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)],
    verifier: Annotated[TokenVerifier, Depends(_token_verifier)],
) -> AccessToken:
    if credentials is None:
        raise _unauthorized("Bearer")
    try:
        return verifier.verify(credentials.credentials)
    except InvalidTokenError as error:
        raise _unauthorized('Bearer error="invalid_token"') from error
    except KeysUnavailableError as error:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE) from error


def _unauthorized(challenge: str) -> HTTPException:
    return HTTPException(status.HTTP_401_UNAUTHORIZED, headers={"WWW-Authenticate": challenge})


def require_scope(scope: str) -> Callable[[AccessToken], AccessToken]:
    def dependency(token: Annotated[AccessToken, Depends(_access_token)]) -> AccessToken:
        if scope not in token.scopes:
            raise HTTPException(
                status.HTTP_403_FORBIDDEN,
                headers={"WWW-Authenticate": f'Bearer error="insufficient_scope", scope="{scope}"'},
            )
        return token

    return dependency
