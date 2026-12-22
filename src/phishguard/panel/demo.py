"""Made-up data to look at the panel without an extension: phishguard-panel demo."""

from __future__ import annotations

import random
from datetime import date, timedelta
from uuid import UUID

from .store import Store

USER, PASSWORD = "demo", "phishguard-demo"


def _reason(code: str, severity: str, title: str, detail: str = "", module: str = "url") -> dict:
    return {"module": module, "code": code, "severity": severity, "title": title, "detail": detail}


_BANK = {
    "email": {
        "subject": "Hesabınız askıya alındı",
        "from": '"Örnek Banka" <guvenlik@ornekbanka-destek.example>',
        "body": "Sayın müşterimiz,\n\nHesabınızda olağan dışı bir işlem tespit edildi. 24 saat içinde "
        "kimliğinizi doğrulamazsanız hesabınız kapatılacaktır.\n\nDoğrulamak için aşağıdaki bağlantıya "
        "tıklayın.\n\nÖrnek Banka Güvenlik Ekibi",
        "links": [
            {"url": "http://ornekbanka-destek.example/giris?id=4821", "text": "www.ornekbanka.example"},
        ],
        "attachments": [],
        "headers": {
            "reply-to": ["yanit@posta.example"],
            "authentication-results": ["mx.google.com; dkim=none; spf=fail; dmarc=fail"],
        },
    },
    "assessment": {
        "score": 86.2,
        "category": "Phishing",
        "reasons": [
            _reason("text_mismatch", "high", "Görünen bağlantı metni ile gerçek hedef farklı",
                    "Görünen: www.ornekbanka.example → gerçek: ornekbanka-destek.example"),
            _reason("phishing_language", "high", "Phishing dil kalıpları tespit edildi",
                    "“hesabınız”, “doğrulamazsanız”", "content"),
            _reason("no_https", "low", "Bağlantı HTTPS kullanmıyor"),
        ],
    },
}  # fmt: skip
_INVOICE = {
    "email": {
        "subject": "Güncel hesap bilgilerimiz",
        "from": '"Yıldız Ambalaj" <muhasebe@yildiz-ambalaj.example>',
        "body": "Merhaba,\n\nBankamızı değiştirdik. Aralık ödemesini ekteki yeni hesaba yapmanızı "
        "rica ederiz.\n\nİyi çalışmalar,\nMuhasebe",
        "links": [],
        "attachments": ["yeni_hesap_bilgileri.pdf"],
        "headers": {},
    },
    "assessment": {"score": 14.0, "category": "Legitimate", "reasons": []},
}
_NEWSLETTER = {
    "email": {
        "subject": "Yılın son eğitim takvimi",
        "from": '"Eğitim Portalı" <bulten@egitimportali.example>',
        "body": "Ocak ayı eğitimlerine kayıtlar başladı.\n\nTakvimi görmek için sitemizi ziyaret edin.",
        "links": [{"url": "https://egitimportali.example/takvim", "text": "Takvimi gör"}],
        "attachments": [],
        "headers": {},
    },
    "assessment": {"score": 31.5, "category": "Suspicious", "reasons": [
        _reason("cue_click", "info", "Bağlantıya tıklama çağrısı", "“ziyaret edin”", "content")]},
}  # fmt: skip

_REPORTS = [
    (_NEWSLETTER, "mert@firma.example", "", "harmless"),
    (_INVOICE, "elif@firma.example", "Yıldız Ambalaj ile çalışıyoruz ama bize böyle bir şey söylemediler.",
     "malicious"),
    (_BANK, "ayse@firma.example", "", "new"),
    (_BANK, "can@firma.example", "Bu bankada hesabım yok.", "new"),
    (_INVOICE, "selin@firma.example", "", "new"),
]  # fmt: skip
_METHODS = {
    "phishing_language": 0.8, "cue_urgency": 0.55, "text_mismatch": 0.4, "no_https": 0.3,
    "brand_lookalike": 0.22, "payment_new_account": 0.12, "attachment_page": 0.08,
}  # fmt: skip


def fill(store: Store) -> None:
    chance = random.Random(7)
    store.set_password(USER, PASSWORD)
    store.add_key("Tüm çalışanlar")
    for number, (mail, reporter, note, status) in enumerate(_REPORTS, 1):
        extra = {"id": str(UUID(int=number)), "reporter": reporter, "note": note, "source": "gmail"}
        store.add_report({**mail, **extra, "extension_version": "demo"})
        if status != "new":
            store.set_status(number, status, USER, copies=False)
    entries = []
    for back in range(120):
        day = date.today() - timedelta(days=back)
        used = _METHODS.items()
        for _ in range(3 if day.weekday() >= 5 else 24):
            checked = chance.randint(5, 40)
            phishing, suspicious = chance.choice((0, 0, 0, 1)), chance.choice((0, 0, 1))
            entries.append({
                "day": day.isoformat(),
                "batch": str(UUID(int=chance.getrandbits(128))),
                "checked": checked,
                "phishing": phishing,
                "suspicious": suspicious,
                "unknown": chance.randint(0, 2),
                "false_alarms": int(chance.random() < 0.04),
                "methods": {c: 1 for c, p in used if phishing + suspicious and chance.random() < p},
            })  # fmt: skip
    store.add_counts(entries)
