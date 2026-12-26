from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

import httpx
from fastapi import FastAPI

from oauth2_demo.client.config import ClientSettings
from oauth2_demo.client.flow_store import FlowStore
from oauth2_demo.client.routes import Services, router
from oauth2_demo.client.session_store import SessionStore
from oauth2_demo.client.token_client import TokenClient


def create_app(
    settings: ClientSettings | None = None, http: httpx.AsyncClient | None = None
) -> FastAPI:
    settings = settings or ClientSettings()

    @asynccontextmanager
    async def lifespan(app: FastAPI) -> AsyncGenerator[None]:
        client = http or httpx.AsyncClient(timeout=5)
        async with client:
            app.state.services = Services(
                settings=settings,
                http=client,
                flows=FlowStore(settings.flow_ttl_seconds),
                sessions=SessionStore(),
                tokens=TokenClient(settings, client),
            )
            yield

    app = FastAPI(title="Notes client", lifespan=lifespan)
    app.include_router(router)
    return app
