"""Passwords, random tokens and rate limits. Standard library only."""

from __future__ import annotations

import hashlib
import hmac
import ipaddress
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


def weakness(password: str, name: str) -> str | None:
    """Why a new password is refused. Length is checked before."""
    plain = password.casefold()
    if len(set(plain)) < 5:
        return "Parola çok basit. Daha çeşitli karakterler kullanın."
    if len(name) >= 4 and name.casefold() in plain:
        return "Parola kullanıcı adınızı içermemeli."
    return None


def temporary_password() -> str:
    """Easy to read out: no letters or digits that look alike, about 78 bits."""
    letters = "abcdefghjkmnpqrstuvwxyz23456789"
    return "-".join("".join(secrets.choice(letters) for _ in range(4)) for _ in range(4))


def network(address: str) -> str:
    """The address that limits are counted for. One IPv6 connection owns a whole /64 of addresses."""
    try:
        ip = ipaddress.ip_address(address)
    except ValueError:
        return address
    if ip.version == 4:
        return address
    return str(ip.ipv4_mapped or ipaddress.IPv6Network((int(ip), 64), strict=False))


def new_token(prefix: str = "") -> str:
    return prefix + secrets.token_urlsafe(32)


def digest(token: str) -> str:
    """Tokens are long and random, so a plain hash is enough to keep a stolen database useless."""
    return hashlib.sha256(token.encode()).hexdigest()


class RateLimiter:
    """Counts events per name in a sliding window. Kept in memory, so the panel runs as one process."""

    def __init__(self, names: int = 50_000) -> None:
        self._names = names
        self._events: dict[str, deque[float]] = {}
        self._lock = threading.Lock()

    def retry_after(self, name: str, limit: int, seconds: int) -> int:
        """Seconds to wait, or 0 when another event is allowed."""
        with self._lock:
            return self._wait(name, limit, seconds)

    def _wait(self, name: str, limit: int, seconds: int) -> int:
        # Old events are not removed here: the same name may also be counted over a longer time.
        since = time.monotonic() - seconds
        recent = [moment for moment in self._events.get(name, ()) if moment > since]
        return 0 if len(recent) < limit else int(recent[-limit] - since) + 1

    def add(self, name: str) -> None:
        with self._lock:
            self._add(name)

    def _add(self, name: str) -> None:
        if name not in self._events and len(self._events) >= self._names:
            # Names come from outside, so they must not pile up. The longest unused half goes.
            by_age = sorted(self._events, key=lambda n: self._events[n][-1])
            for old in by_age[: len(by_age) // 2]:
                del self._events[old]
        self._events.setdefault(name, deque(maxlen=5_000)).append(time.monotonic())

    def take(self, limits: list[tuple[str, int, int]]) -> int:
        """Count an attempt under every (name, limit, seconds), or return the seconds to wait.

        Checking and counting are one step. Otherwise many requests at once would all pass the check.
        """
        with self._lock:
            wait = max(self._wait(*limit) for limit in limits)
            if not wait:
                for name, _, _ in limits:
                    self._add(name)
        return wait

    def give_back(self, limits: list[tuple[str, int, int]]) -> None:
        """The attempt was a success and does not count."""
        with self._lock:
            for name, _, _ in limits:
                events = self._events.get(name)
                if events:
                    events.pop()
                if not events:
                    self._events.pop(name, None)

    def clear(self, name: str) -> None:
        with self._lock:
            self._events.pop(name, None)
