"""Keeps access tokens on the server; the browser only holds a random session id."""

import secrets
import time
from collections.abc import Callable
from dataclasses import dataclass
from threading import Lock


def new_session_id() -> str:
    return secrets.token_urlsafe(32)


@dataclass(frozen=True)
class _Entry:
    access_token: str
    expires_at: float


class SessionStore:
    """In memory, for one process."""

    def __init__(self, clock: Callable[[], float] = time.monotonic) -> None:
        self._clock = clock
        self._entries: dict[str, _Entry] = {}
        self._lock = Lock()

    def save(self, session_id: str, access_token: str, expires_in: int) -> None:
        with self._lock:
            self._entries[session_id] = _Entry(access_token, self._clock() + expires_in)

    def access_token(self, session_id: str) -> str | None:
        with self._lock:
            entry = self._entries.get(session_id)
            if entry is not None and entry.expires_at <= self._clock():
                del self._entries[session_id]
                entry = None
        return entry.access_token if entry else None
