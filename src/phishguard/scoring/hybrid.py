"""Combine the module scores into one 0-100 risk score."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from pathlib import Path

LEGITIMATE, SUSPICIOUS, PHISHING = "Legitimate", "Suspicious", "Phishing"
UNKNOWN = "Unknown"
MODULES = ("content", "url", "header")


@dataclass
class ScoringConfig:
    """Weights and thresholds. The values in use are chosen on the validation set."""

    weights: dict[str, float] = field(default_factory=lambda: {"content": 1.0, "url": 0.4, "header": 0.3})
    suspicious_threshold: float = 40.0
    phishing_threshold: float = 60.0

    def save(self, path: Path) -> None:
        path.write_text(json.dumps(asdict(self), indent=2) + "\n", encoding="utf-8")

    @classmethod
    def load(cls, path: Path) -> ScoringConfig:
        return cls(**json.loads(path.read_text(encoding="utf-8")))

    def combine(self, scores: dict[str, float | None]) -> tuple[float | None, dict[str, float]]:
        """Weighted noisy-OR: 1 - product(1 - weight * score). Also returns each module's share.

        A weight is the highest risk a module can raise on its own. The formula treats a score
        of 0 and missing data alike: "nothing suspicious found" is not proof of safety, so a
        clean header cannot cancel a phishing text the way it would in a weighted average.
        """
        parts = {m: self.weights[m] * float(scores[m]) / 100.0 for m in MODULES if scores.get(m) is not None}
        if not parts:
            return None, {}
        remaining = 1.0
        for part in parts.values():
            remaining *= 1.0 - part
        return 100.0 * (1.0 - remaining), {m: 100.0 * part for m, part in parts.items()}

    def categorize(self, score: float) -> str:
        if score >= self.phishing_threshold:
            return PHISHING
        if score >= self.suspicious_threshold:
            return SUSPICIOUS
        return LEGITIMATE
