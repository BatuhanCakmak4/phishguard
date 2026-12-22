"""Password hashing, random tokens and rate limits. Standard library only."""

from __future__ import annotations

import hashlib
import hmac
import secrets
import threading
import time
from collections import deque

MIN_PASSWORD = 12
_N, _R, _P = 2**15, 8, 1  # about 32 MB and 0.1 s a try
_SLOTS = threading.Semaphore(4)  # keeps many sign-ins at once from using up the memory


def _scrypt(password: str, salt: bytes, n: int, r: int, p: int) -> bytes:
    with _SLOTS:
        return hashlib.scrypt(password.encode(), salt=salt, n=n, r=r, p=p, maxmem=256 * n * r, dklen=32)


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    return f"scrypt${_N}${_R}${_P}${salt.hex()}${_scrypt(password, salt, _N, _R, _P).hex()}"


def check_password(password: str, stored: str) -> bool:
    _, n, r, p, salt, digest = stored.split("$")
    return hmac.compare_digest(_scrypt(password, bytes.fromhex(salt), int(n), int(r), int(p)).hex(), digest)


def new_token(prefix: str = "") -> str:
    return prefix + secrets.token_urlsafe(32)


def digest(token: str) -> str:
    """Tokens are long and random, so a plain hash is enough to keep a stolen database useless."""
    return hashlib.sha256(token.encode()).hexdigest()


class RateLimiter:
    """Counts events per name in a sliding window. Kept in memory, so the panel runs as one process."""

    def __init__(self) -> None:
        self._events: dict[str, deque[float]] = {}
        self._lock = threading.Lock()

    def retry_after(self, name: str, limit: int, seconds: int) -> int:
        """Seconds to wait, or 0 when another event is allowed."""
        now = time.monotonic()
        with self._lock:
            events = self._events.get(name)
            if not events:
                return 0
            while events and events[0] <= now - seconds:
                events.popleft()
            if not events:
                del self._events[name]
                return 0
            return 0 if len(events) < limit else int(events[0] + seconds - now) + 1

    def add(self, name: str) -> None:
        with self._lock:
            if len(self._events) > 50_000:  # names come from outside, so they must not pile up
                self._events.clear()
            self._events.setdefault(name, deque(maxlen=5_000)).append(time.monotonic())

    def clear(self, name: str) -> None:
        with self._lock:
            self._events.pop(name, None)
