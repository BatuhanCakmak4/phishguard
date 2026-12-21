"""Plain data objects shared by the independent analysis modules."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass(slots=True)
class Link:
    """A link found in a message. ``text`` is the visible label of an HTML anchor."""

    url: str
    text: str | None = None


@dataclass(slots=True)
class ParsedEmail:
    subject: str = ""
    body: str = ""
    links: list[Link] = field(default_factory=list)
    # Lower-cased header name -> values in the order they appear in the message.
    headers: dict[str, list[str]] = field(default_factory=dict)

    def header(self, name: str) -> str | None:
        values = self.headers.get(name.lower())
        return values[0] if values else None


@dataclass(slots=True)
class Finding:
    """One human-readable reason. ``points`` is 0 for purely informative findings."""

    code: str
    severity: str  # info | low | medium | high
    title: str
    detail: str = ""
    points: int = 0


@dataclass(slots=True)
class ModuleResult:
    """Output of one analysis module.

    ``available`` is False when the module had nothing to judge. That is different from a
    score of 0, and the scorer leaves such modules out instead of counting them as safe.
    """

    name: str
    available: bool
    score: float
    findings: list[Finding] = field(default_factory=list)
    details: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def combine_points(points: list[int]) -> float:
    """Noisy-OR: independent signals add up, but the result never exceeds 100."""
    remaining = 1.0
    for value in points:
        remaining *= 1.0 - min(max(value, 0), 100) / 100.0
    return round(100.0 * (1.0 - remaining), 2)
