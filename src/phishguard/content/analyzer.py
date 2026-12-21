"""Content module: applies the trained model to subject and body."""

from __future__ import annotations

from ..schemas import Finding, ModuleResult, ParsedEmail
from .cues import find_cues
from .model import ContentModel
from .preprocessing import compose, english_ratio, normalize, tokenize

MIN_COVERAGE = 0.5
MIN_KNOWN_WORDS = 3
MIN_ENGLISH = 0.12
SHORT_TEXT = 12  # Too few words to judge the language by function words.


def is_supported(model: ContentModel, text: str) -> bool:
    share, known = model.coverage(text)
    if share < MIN_COVERAGE or known < MIN_KNOWN_WORDS:
        return False
    words = tokenize(normalize(text))
    return len(words) < SHORT_TEXT or english_ratio(words) >= MIN_ENGLISH


def analyze_content(model: ContentModel, email: ParsedEmail) -> ModuleResult:
    text = compose(email.subject, email.body)
    share, known = model.coverage(text)
    cues = find_cues(text)
    details = {"coverage": round(share, 3), "known_words": known}
    if not is_supported(model, text):
        title = "Metin değerlendirilemedi" if text else "Metin boş"
        note = Finding(
            "low_coverage",
            "info",
            title,
            "Metin çok kısa ya da modelin eğitildiği dilin (İngilizce) dışında. "
            "İçerik modülü skora katılmaz.",
        )
        return ModuleResult(
            "content", False, 0.0, [note, *cues], details | {"terms": {"phishing": [], "legitimate": []}}
        )

    score = round(float(model.scores([text])[0]), 2)
    terms = model.explain(text)
    details["terms"] = terms
    findings: list[Finding] = []
    if score >= 50 and terms["phishing"]:
        words = ", ".join(f"“{t['label']}”" for t in terms["phishing"][:5])
        findings.append(
            Finding(
                "phishing_language",
                "high" if score >= 80 else "medium",
                "Phishing dil kalıpları tespit edildi",
                words,
                round(score),
            )
        )
    elif terms["legitimate"]:
        words = ", ".join(f"“{t['label']}”" for t in terms["legitimate"][:5])
        findings.append(
            Finding("legitimate_language", "info", "Metnin dili meşru e-postalara daha yakın", words)
        )
    return ModuleResult("content", True, score, findings + cues, details)
