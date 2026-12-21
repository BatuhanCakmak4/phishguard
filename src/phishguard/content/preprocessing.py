"""Text normalisation and tokenisation used identically in training and inference."""

from __future__ import annotations

import re
import unicodedata

URL_TOKEN, EMAIL_TOKEN, NUM_TOKEN, MONEY_TOKEN = "urltoken", "emailtoken", "numtoken", "moneytoken"
PLACEHOLDER_LABELS = {
    URL_TOKEN: "[bağlantı]",
    EMAIL_TOKEN: "[e-posta]",
    NUM_TOKEN: "[sayı]",
    MONEY_TOKEN: "[para]",
}

_INVISIBLE = re.compile(r"[\u00ad\u200b-\u200f\u202a-\u202e\u2060-\u2064\ufeff\u034f]")
_URL = re.compile(r"(?:https?://|www\.)\S+", re.I)
_EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)*")
_MONEY = re.compile(r"(?:[$€£₺¥]\s?\d[\d.,]*|\b\d[\d.,]*\s?(?:usd|eur|gbp|try|tl|dollars?|euros?)\b)", re.I)
_NUMBER = re.compile(r"\b\d[\d.,:/-]*\b")
_TOKEN = re.compile(r"[^\W\d_]+(?:'[^\W\d_]+)?")

_STOPWORDS = frozenset(
    "the to and of a in is you your for this that on we our with it be are have has not as by or if "
    "from at will can please was i an all any no been but do so us me my he they their which".split()
)


def normalize(text: str) -> str:
    """Lower-case and replace volatile strings with placeholders.

    URLs, addresses and amounts are unique to a message. Keeping them would let the model
    memorise campaigns, and it would duplicate the job of the independent URL module.
    """
    text = unicodedata.normalize("NFKC", text)
    text = _INVISIBLE.sub("", text).replace("’", "'").replace("‘", "'")
    text = _URL.sub(f" {URL_TOKEN} ", text)
    text = _EMAIL.sub(f" {EMAIL_TOKEN} ", text)
    text = _MONEY.sub(f" {MONEY_TOKEN} ", text)
    text = _NUMBER.sub(f" {NUM_TOKEN} ", text)
    return " ".join(text.lower().split())


def tokenize(text: str) -> list[str]:
    """Split normalised text into words.

    Stop words stay in: "your account has been" is a stronger pattern than "account".
    """
    return [token for token in _TOKEN.findall(text) if 1 < len(token) <= 30]


def english_ratio(words: list[str]) -> float:
    """Share of common English function words: about 0.35 in prose, near 0 in other languages."""
    return sum(w in _STOPWORDS for w in words) / len(words) if words else 0.0


def compose(subject: str, body: str) -> str:
    return f"{subject}\n{body}".strip()
