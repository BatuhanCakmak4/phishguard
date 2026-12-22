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
# Mailing footers and copyright lines. Almost every bulk mail has them, honest or not, but the old
# legitimate corpora do not, so a model would wrongly learn them as signs of phishing. The window is
# short on purpose: a sender cannot hide a whole message behind the word "unsubscribe".
_FOOTER = re.compile(
    r"\bunsubscrib\w*|\bopt[- ]out\b|\ball rights reserved|©|\bcopyright\b|"
    r"\bview (?:this|in)\b[^.!?\n]{0,20}\bbrowser|\be-?mail (?:notification )?preferences|"
    r"abonelikten|listeden (?:çık|ayrıl)|tüm hakları saklı",
    re.I,
)
_FOOTER_WINDOW = 80
_SENTENCE_END = re.compile(r"[.!?\n]")
_TOKEN = re.compile(r"[^\W\d_]+(?:'[^\W\d_]+)?")

_STOPWORDS = frozenset(
    "the to and of a in is you your for this that on we our with it be are have has not as by or if "
    "from at will can please was i an all any no been but do so us me my he they their which".split()
)

_TURKISH_LETTERS = re.compile("[ğış]")
# Common endings, for text typed without Turkish letters: "hesabiniz", "bilgileri", "ediliyor".
_TURKISH_ENDING = re.compile(
    r"\w{2,}(?:[iu]n[iu]z(?:[ae]|[iu]|d[ae]n?|[iu]n)?|[iu]yor\w*|l[ae]r[iu](?:n[iu]|n)?|m[iu]st[iu]r|m[ae]kt[ae]\w*)$"
)
# Without words such as "de", "en" and "ile", which also occur in French, Spanish or Portuguese.
_TURKISH_WORDS = frozenset(
    "ve bir bu icin daha gibi olarak olan sizin size sizi siz biz lutfen merhaba sayin ancak veya cok "
    "kadar uzere gore tarafindan degil yok tum ise hemen simdi bugun asagidaki tarihinde tesekkurler "
    "hesabiniz numarali musterimiz degerli uzerinden sonra once".split()
)
TURKISH_PREFIX = 6
MIN_LANGUAGE_RATIO = 0.12


def drop_footers(text: str) -> str:
    """Remove the sentence around each footer phrase, at most 80 characters to either side."""
    kept, position = [], 0
    for match in _FOOTER.finditer(text):
        start, end = max(position, match.start() - _FOOTER_WINDOW), match.end()
        for stop in _SENTENCE_END.finditer(text, start, max(start, match.start())):
            start = stop.end()
        following = _SENTENCE_END.search(text, end, end + _FOOTER_WINDOW)
        end = following.start() if following else min(len(text), end + _FOOTER_WINDOW)
        kept.append(text[position:start])
        position = max(position, end)
    return " ".join([*kept, text[position:]])


def normalize(text: str) -> str:
    """Lower-case and replace volatile strings with placeholders.

    URLs, addresses and amounts are unique to a message. Keeping them would let the model
    memorise campaigns, and it would duplicate the job of the independent URL module.
    """
    text = unicodedata.normalize("NFKC", text)
    text = _INVISIBLE.sub("", text).replace("’", "'").replace("‘", "'")
    text = drop_footers(text)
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


def fold_turkish(text: str) -> str:
    """Map Turkish letters to ASCII, so "ŞİFRENİZ", "şifreniz" and "sifreniz" are the same word."""
    decomposed = unicodedata.normalize("NFKD", text.replace("ı", "i").replace("İ", "I"))
    return "".join(ch for ch in decomposed if not unicodedata.combining(ch))


def normalize_turkish(text: str) -> str:
    return fold_turkish(normalize(text.replace("İ", "i")))


def tokenize_turkish(text: str) -> list[str]:
    """Words cut to their first letters.

    Turkish adds suffixes to the stem: hesabınız, hesabınızı and hesabınızdan are one word for
    our purpose. Keeping a fixed-length prefix is a simple stemmer that works well for Turkish.
    """
    return [w if w in PLACEHOLDER_LABELS else w[:TURKISH_PREFIX] for w in tokenize(text)]


def turkish_ratio(words: list[str]) -> float:
    """Share of words that contain ğ, ı or ş, have a Turkish ending or are common function words."""

    def is_turkish(word: str) -> bool:
        folded = fold_turkish(word)
        return bool(
            _TURKISH_LETTERS.search(word) or folded in _TURKISH_WORDS or _TURKISH_ENDING.match(folded)
        )

    return sum(map(is_turkish, words)) / len(words) if words else 0.0


def detect_language(words: list[str], minimum: float = MIN_LANGUAGE_RATIO) -> str | None:
    """ "en", "tr", or None when neither language is clearly present."""
    english, turkish = english_ratio(words), turkish_ratio(words)
    if max(english, turkish) < minimum:
        return None
    return "tr" if turkish > english else "en"


def compose(subject: str, body: str) -> str:
    return f"{subject}\n{body}".strip()
