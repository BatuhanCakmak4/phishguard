"""Content module: applies the trained model to subject and body."""

from __future__ import annotations

from ..schemas import Finding, ModuleResult, ParsedEmail
from .cues import find_cues
from .model import ContentModel
from .preprocessing import MIN_LANGUAGE_RATIO, compose, detect_language, normalize, tokenize

MIN_COVERAGE = 0.5
MIN_KNOWN_WORDS = 3
SHORT_TEXT = 12  # Too few words to judge the language by function words.


def choose_model(models: dict[str, ContentModel], text: str) -> ContentModel:
    """Turkish text goes to the Turkish model. Everything else goes to the English one, which then
    decides whether it can read the text at all."""
    language = detect_language(tokenize(normalize(text)))
    return models.get(language or "en") or models["en"]


def is_supported(model: ContentModel, text: str) -> bool:
    share, known = model.coverage(text)
    if share < MIN_COVERAGE or known < MIN_KNOWN_WORDS:
        return False
    words = tokenize(normalize(text))
    if len(words) < SHORT_TEXT and model.language == "en":
        return True
    return detect_language(words, MIN_LANGUAGE_RATIO) == model.language


def analyze_content(models: dict[str, ContentModel], email: ParsedEmail) -> ModuleResult:
    text = compose(email.subject, email.body)
    model = choose_model(models, text)
    share, known = model.coverage(text)
    cues = find_cues(text)
    details = {"coverage": round(share, 3), "known_words": known, "language": model.language}
    if not is_supported(model, text):
        title = "Metin değerlendirilemedi" if text else "Metin boş"
        note = Finding(
            "low_coverage",
            "info",
            title,
            "Metin çok kısa ya da modelin eğitildiği dillerin (İngilizce, Türkçe) dışında. "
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
