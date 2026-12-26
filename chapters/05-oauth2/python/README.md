# OAuth 2.0 + PKCE demo: Python

A notes client (port 8000) reads a user's notes from a notes API (port 8001) with an access
token from Keycloak (port 8080). The protocol is described in [../README.md](../README.md).

Needs Docker and [uv](https://docs.astral.sh/uv/). Run the commands from this folder.

## Run it

Start Keycloak (the first start takes a while):

```bash
docker compose -f ../keycloak/compose.yaml up -d
```

Start the API:

```bash
uv run uvicorn --factory oauth2_demo.api.app:create_app --port 8001 --no-access-log
```

In a second terminal, start the client:

```bash
uv run uvicorn --factory oauth2_demo.client.app:create_app --port 8000 --no-access-log
```

Open <http://localhost:8000/login> and sign in as the test user defined in
[../keycloak/realm.json](../keycloak/realm.json). Use `localhost`, not `127.0.0.1`: the session
cookie and the registered redirect URI are both tied to that name.

`--no-access-log` keeps authorization codes, which arrive in the callback URL, out of the logs.

## Test

```bash
uv run pytest tests/unit
```

The integration tests need Keycloak running, and ports 8000 and 8001 free:

```bash
uv run pytest tests/integration
```

## Check

```bash
uv run ruff format --check
```

```bash
uv run ruff check
```

```bash
uv run pyright
```

## Devcontainer

Open the `05-oauth2` folder in an editor that supports devcontainers and choose
"OAuth 2.0 demo (Python)". It starts Keycloak too; the commands above work inside it, except
the `docker compose` one.

## Layout

| Path | Job |
| --- | --- |
| `src/oauth2_demo/client/` | Sign-in: PKCE, `state`, code exchange, server-side tokens |
| `src/oauth2_demo/api/` | Verifies the access token and serves the notes |
| `tests/unit/` | No network: fake keys, token endpoint and API |
| `tests/integration/` | Step definitions for [../features](../features), against real Keycloak |

## Demo limits

Sign-in attempts and tokens are held in memory, so run one process of each app. There is no
HTTPS, logout or refresh token. `start-dev` Keycloak is for local use only. For HTTPS set
`CLIENT_SECURE_COOKIES=true`.
