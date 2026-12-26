from pydantic_settings import BaseSettings, SettingsConfigDict


class ClientSettings(BaseSettings):
    model_config = SettingsConfigDict(env_prefix="CLIENT_", frozen=True)

    issuer: str = "http://localhost:8080/realms/oauth2-demo"
    client_id: str = "notes-client"
    redirect_uri: str = "http://localhost:8000/callback"
    scope: str = "notes:read"
    api_url: str = "http://localhost:8001"
    flow_ttl_seconds: int = 600
    # Set to true anywhere that is served over HTTPS.
    secure_cookies: bool = False

    @property
    def authorization_endpoint(self) -> str:
        return f"{self.issuer}/protocol/openid-connect/auth"

    @property
    def token_endpoint(self) -> str:
        return f"{self.issuer}/protocol/openid-connect/token"
