# OAuth 2.0 Authorization Code + PKCE

The demo for the "OAuth 2.0 & PKCE" chapter. Each language implements the same client and API
against the same Keycloak realm and passes the same scenarios.

| Path | Contents |
| --- | --- |
| `keycloak/` | Authorization server: Compose file and imported realm |
| `features/` | Shared Gherkin scenarios |
| `python/` | [Python implementation](python/README.md) |

## Flow

```mermaid
sequenceDiagram
    actor B as Browser
    participant C as Client :8000
    participant K as Keycloak :8080
    participant A as Notes API :8001

    B->>C: GET /login
    Note over C: Create state and code_verifier,<br/>bind them to the session
    C-->>B: Redirect with code_challenge (S256) and state
    B->>K: Authorization request, then sign in
    K-->>B: Redirect to /callback with code and state
    B->>C: GET /callback
    Note over C: Check state, use it once
    C->>K: code + code_verifier
    alt Verifier matches the challenge
        K-->>C: Access token
        C-->>B: New session cookie
        B->>C: GET /notes
        C->>A: Bearer access token
        Note over A: Check signature, iss, aud, exp, scope
        A-->>C: Notes
        C-->>B: Notes
    else Wrong verifier or reused code
        K-->>C: invalid_grant
        C-->>B: Sign-in rejected
    end
```

## Pseudocode

Client:

```txt
GET /login
    session_id = cookie or random_urlsafe(32 bytes)
    verifier   = random_urlsafe(32 bytes)              # 43 characters
    challenge  = base64url_nopad(sha256(verifier))
    state      = random_urlsafe(32 bytes)
    flows[state] = (session_id, verifier, expires_at)
    redirect to /authorize?response_type=code&client_id&redirect_uri&scope
                           &state&code_challenge=challenge&code_challenge_method=S256

GET /callback?code&state
    flow = flows[state]
    reject if flow is missing, expired, or belongs to another session
    delete flows[state]                                # single use
    reject if there is an error or no code
    token = POST /token (grant_type=authorization_code, client_id, redirect_uri,
                         code, code_verifier=flow.verifier)
    session_id = random_urlsafe(32 bytes)              # new id on sign-in
    sessions[session_id] = token                       # never sent to the browser

GET /notes
    reject if the session has no unexpired token
    return GET api/api/notes with "Authorization: Bearer <token>"
```

API:

```txt
GET /api/notes
    token = bearer token, else 401
    key   = public key from the issuer's JWKS matching the token
    verify signature (RS256 only), iss, aud, exp, sub, else 401
    require "notes:read" in scope, else 403
    return notes
```

## HTTP contract

Every language implements exactly this.

### Notes API, port 8001

`GET /api/notes` with `Authorization: Bearer <access token>` returns `200`:

```json
[
  { "title": "Read RFC 7636", "owner": "<sub claim of the token>" },
  { "title": "Try PKCE", "owner": "<sub claim of the token>" }
]
```

The titles and their order are fixed: the scenarios check them.

| Status | When | `WWW-Authenticate` |
| --- | --- | --- |
| `401` | No bearer token | `Bearer` |
| `401` | Bad signature, algorithm, `iss`, `aud` or `exp`, or a missing `exp` or `sub` | `Bearer error="invalid_token"` |
| `403` | Valid token without `notes:read` | `Bearer error="insufficient_scope", scope="notes:read"` |
| `503` | The signing keys cannot be fetched | |

### Client, port 8000

The session cookie is `notes_session`: `HttpOnly`, `SameSite=Lax`, and `Secure` over HTTPS.

| Request | Status | When |
| --- | --- | --- |
| `GET /login` | `302` | Redirects to Keycloak and sets the session cookie |
| `GET /callback` | `303` | Signed in: new session cookie, redirects to `/notes` |
| | `400` | Unknown, expired, reused or other session's `state` |
| | `400` | Authorization error, no `code`, or the token endpoint refused the code |
| | `502` | The token endpoint is unreachable or its answer is unusable |
| `GET /notes` | `200` | The API's JSON, unchanged |
| | `401` | Not signed in, or the token has expired |
| | `502` | The API is unreachable or refused the request |

Error bodies are not part of the contract.

## What each check stops

| Check | Stops |
| --- | --- |
| `state` bound to the session, used once | Login CSRF and replayed callbacks |
| `code_verifier` | Exchange of a stolen authorization code |
| New session id on sign-in | Session fixation |
| `aud` | A token meant for another API |
| `scope` | A token used beyond what was granted |

OIDC `nonce` and ID token validation are not covered here.
