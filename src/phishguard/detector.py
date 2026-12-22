"""Facade that runs the three modules and explains the combined result."""

from __future__ import annotations

from pathlib import Path

from . import config
from .content.analyzer import analyze_content
from .content.model import ContentModel
from .header.analyzer import analyze_headers
from .schemas import ParsedEmail
from .scoring.hybrid import LEGITIMATE, UNKNOWN, ScoringConfig
from .url.analyzer import analyze_urls

DISCLAIMER = "Risk skoru bir olasılık değildir; 0–100 arası göreli bir risk göstergesidir."
_ORDER = {"high": 0, "medium": 1, "low": 2, "info": 3}


class ModelNotTrainedError(RuntimeError):
    pass


class Detector:
    def __init__(self, models: dict[str, ContentModel], scoring: ScoringConfig) -> None:
        self.models = models
        self.scoring = scoring

    @classmethod
    def load(cls, model_dir: Path | None = None) -> Detector:
        directory = model_dir or config.MODEL_DIR
        paths = {language: directory / name for language, name in config.MODEL_FILES.items()}
        scoring_path = directory / config.SCORING_FILE
        if not paths["en"].exists() or not scoring_path.exists():
            raise ModelNotTrainedError(f"Model bulunamadı: {directory}. Önce 'phishguard train' çalıştırın.")
        models = {language: ContentModel.load(path) for language, path in paths.items() if path.exists()}
        return cls(models, ScoringConfig.load(scoring_path))

    def analyze(self, email: ParsedEmail) -> dict:
        modules = [analyze_content(self.models, email), analyze_urls(email.links), analyze_headers(email)]
        raw = {m.name: m.score if m.available else None for m in modules}
        score, shares = self.scoring.combine(raw)
        category = self.scoring.categorize(score) if score is not None else UNKNOWN
        if category == LEGITIMATE and raw["content"] is None:
            # The text could not be read, so the absence of other signals proves nothing.
            category = UNKNOWN

        reasons = [
            {"module": m.name, "code": f.code, "severity": f.severity, "title": f.title, "detail": f.detail}
            for m in modules
            for f in m.findings
            if f.points > 0 or f.code.startswith("cue_")
        ]
        reasons.sort(key=lambda r: _ORDER[r["severity"]])
        payload = {}
        for m in modules:
            payload[m.name] = m.to_dict() | {
                "weight": self.scoring.weights[m.name],
                "share": round(shares.get(m.name, 0.0), 1),
            }
        return {
            "score": round(score, 1) if score is not None else None,
            "category": category,
            "thresholds": {
                "suspicious": self.scoring.suspicious_threshold,
                "phishing": self.scoring.phishing_threshold,
            },
            "disclaimer": DISCLAIMER,
            "reasons": reasons,
            "modules": payload,
            "email": {"subject": email.subject, "body": email.body, "from": email.header("from") or ""},
        }
