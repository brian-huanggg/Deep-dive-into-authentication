"""Remembers each sign-in attempt between /login and /callback."""

import hmac
import secrets
import time
from collections.abc import Callable
from dataclasses import dataclass
from threading import Lock

from oauth2_demo.client.pkce import generate_verifier


@dataclass(frozen=True)
class Flow:
    state: str
    session_id: str
    verifier: str
    expires_at: float


class FlowStore:
    """In memory, for one process. A real deployment needs a shared store."""

    def __init__(self, ttl_seconds: float, clock: Callable[[], float] = time.monotonic) -> None:
        self._ttl_seconds = ttl_seconds
        self._clock = clock
        self._flows: dict[str, Flow] = {}
        self._lock = Lock()

    def start(self, session_id: str) -> Flow:
        flow = Flow(
            state=secrets.token_urlsafe(32),
            session_id=session_id,
            verifier=generate_verifier(),
            expires_at=self._clock() + self._ttl_seconds,
        )
        with self._lock:
            self._drop_expired()
            self._flows[flow.state] = flow
        return flow

    def consume(self, state: str, session_id: str) -> str | None:
        """Return the verifier once, and only to the session that started the flow."""
        with self._lock:
            self._drop_expired()
            flow = self._flows.get(state)
            if flow is None or not hmac.compare_digest(
                flow.session_id.encode(), session_id.encode()
            ):
                return None
            del self._flows[state]
        return flow.verifier

    def _drop_expired(self) -> None:
        now = self._clock()
        for state in [s for s, flow in self._flows.items() if flow.expires_at <= now]:
            del self._flows[state]
