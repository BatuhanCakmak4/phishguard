"""Six-digit codes of authenticator apps (TOTP, RFC 6238) and the QR code that sets one up."""

from __future__ import annotations

import base64
import hashlib
import hmac
import re
import secrets
import time
from urllib.parse import quote, urlencode

import segno

ISSUER = "PhishGuard"
_SECONDS = 30
_DRIFT = 1  # steps before and after now, for clocks that are a little off


def new_secret() -> str:
    return base64.b32encode(secrets.token_bytes(20)).decode()


def code_at(secret: str, step: int) -> str:
    mac = hmac.digest(base64.b32decode(secret), step.to_bytes(8, "big"), hashlib.sha1)
    start = mac[-1] & 15
    return f"{(int.from_bytes(mac[start : start + 4], 'big') & 0x7FFFFFFF) % 1_000_000:06d}"


def matching_step(secret: str, code: str, after: int = 0) -> int | None:
    """The time step the code belongs to, if it is valid now and later than `after`, the last one used."""
    code = re.sub(r"\s", "", code)
    if not re.fullmatch(r"[0-9]{6}", code):
        return None
    now = int(time.time()) // _SECONDS
    for step in range(now - _DRIFT, now + _DRIFT + 1):
        if step > after and hmac.compare_digest(code_at(secret, step), code):
            return step
    return None


def qr_rows(secret: str, user: str) -> list[str]:
    """The setup address as rows of 0 and 1. Drawn in the browser, so the secret is never an image file."""
    address = f"otpauth://totp/{quote(f'{ISSUER}:{user}', safe='')}?" + urlencode(
        {"secret": secret, "issuer": ISSUER}
    )
    return ["".join("1" if dark else "0" for dark in row) for row in segno.make(address, micro=False).matrix]
