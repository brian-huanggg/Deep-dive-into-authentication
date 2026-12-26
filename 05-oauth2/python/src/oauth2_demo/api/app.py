from fastapi import FastAPI
from jwt import PyJWKClient

from oauth2_demo.api.config import ApiSettings
from oauth2_demo.api.routes import router
from oauth2_demo.api.verifier import KeyResolver, TokenVerifier


def create_app(
    settings: ApiSettings | None = None, key_resolver: KeyResolver | None = None
) -> FastAPI:
    settings = settings or ApiSettings()
    app = FastAPI(title="Notes API")
    app.state.token_verifier = TokenVerifier(
        settings.issuer, settings.audience, key_resolver or _jwks_resolver(settings.jwks_url)
    )
    app.include_router(router)
    return app


def _jwks_resolver(jwks_url: str) -> KeyResolver:
    jwks = PyJWKClient(jwks_url, timeout=5)
    return lambda token: jwks.get_signing_key_from_jwt(token).key
