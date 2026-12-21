"""Named persuasion patterns, used only to explain a result in words.

They never change the score. The decision comes from the trained model; these rules only
give a readable name to what is in the text.
"""

from __future__ import annotations

import re

from ..schemas import Finding

_CUES: list[tuple[str, str, str]] = [
    (
        "urgency",
        "Aciliyet baskısı",
        r"urgent(?:ly)?|immediate(?:ly)?(?: action| response| attention)?|action required|"
        r"within \d+ ?(?:hours?|days?)|as soon as possible|final (?:notice|warning|reminder)|"
        r"limited time|expires? (?:today|soon)|acil(?:en)?|hemen|derhal|son uyarı|\d+ saat içinde",
    ),
    (
        "threat",
        "Hesap kapatma veya askıya alma tehdidi",
        r"(?:account|access|service|mailbox|card)\b[^.!?\n]{0,40}\b(?:suspend|limit|restrict|terminat|"
        r"deactivat|clos|lock|block|disabl)\w*|(?:hesab|kart|eriş)\w*[^.!?\n]{0,40}"
        r"(?:askıya|kapat|kısıtla|bloke|dondur)\w*",
    ),
    (
        "verification",
        "Kimlik veya hesap doğrulama isteği",
        r"(?:verify|confirm|validate|re-?activate)\w*\b[^.!?\n]{0,25}\b(?:account|identity|information|"
        r"details|e-?mail|password|billing)|(?:hesab|kimli|bilgi)\w*[^.!?\n]{0,25}(?:doğrula|onayla)\w*",
    ),
    (
        "credentials",
        "Parola veya oturum bilgisi",
        r"password (?:has |will |is )?(?:expir|reset|chang)\w*|unusual (?:login|sign[- ]?in|activity)\w*|"
        r"(?:log|sign)[- ]?in attempt|şifre\w*[^.!?\n]{0,20}(?:yenile|güncelle|süre)\w*|olağan ?dışı",
    ),
    (
        "payment",
        "Ödeme bilgisi isteği",
        r"(?:update|confirm|verify)\w*[^.!?\n]{0,20}(?:payment|billing|card)|payment (?:failed|declined)|"
        r"(?:overdue|unpaid) invoice|ödeme\w*[^.!?\n]{0,25}(?:güncelle|başarısız|onayla)\w*",
    ),
    (
        "click",
        "Bağlantıya tıklama çağrısı",
        r"click (?:here|below|the (?:link|button))|follow (?:this|the) link|"
        r"(?:buraya|bağlantıya|linke) tıkla\w*",
    ),
    (
        "reward",
        "Ödül veya para vaadi",
        r"you (?:have |'ve )?(?:been selected|won)|claim your|(?:gift card|lottery|inheritance|jackpot)|"
        r"kazandınız|ödülünüz|hediye çeki",
    ),
]
CUES = [(code, title, re.compile(rf"\b(?:{pattern})", re.I)) for code, title, pattern in _CUES]


def find_cues(text: str) -> list[Finding]:
    findings = []
    for code, title, pattern in CUES:
        hits = list(dict.fromkeys(" ".join(m.group(0).split()) for m in pattern.finditer(text)))
        if hits:
            findings.append(Finding(f"cue_{code}", "info", title, ", ".join(f"“{h}”" for h in hits[:4])))
    return findings
