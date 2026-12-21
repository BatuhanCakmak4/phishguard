"""Sender identity and SPF/DKIM/DMARC analysis.

Missing or unverifiable information is reported but never scored: absence is not evidence.
"""

from __future__ import annotations

import re
from email.utils import parseaddr

from ..schemas import Finding, ModuleResult, ParsedEmail, combine_points
from ..url.analyzer import detect_brand_abuse, registered_domain
from ..url.brands import BRANDS

_AUTH = re.compile(r"\b(spf|dkim|dmarc)\s*=\s*([a-z]+)", re.I)
_EMAIL = re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+")
_FREE_MAIL = frozenset(
    "gmail.com yahoo.com hotmail.com outlook.com live.com aol.com icloud.com mail.ru yandex.com "
    "proton.me protonmail.com gmx.com gmx.de mail.com zoho.com".split()
)
_FAIL_POINTS = {
    ("spf", "fail"): 30,
    ("spf", "softfail"): 15,
    ("dkim", "fail"): 25,
    ("dmarc", "fail"): 45,
}


def address_domain(value: str | None) -> tuple[str, str, str]:
    """Return (display name, address, registered domain)."""
    if not value:
        return "", "", ""
    name, address = parseaddr(value)
    if "@" not in address:
        match = _EMAIL.search(value)
        address = match.group(0) if match else ""
    host = address.rsplit("@", 1)[-1].strip("<> .").lower() if "@" in address else ""
    return name.strip(), address.lower(), registered_domain(host) if host else ""


def parse_authentication(email: ParsedEmail) -> dict[str, str]:
    """Read verdicts written by the receiving server; 'unknown' when there are none.

    Only the first (topmost) Authentication-Results header is read. Servers prepend headers,
    so lower ones may have been written by the sender.
    """
    verdicts = {"spf": "unknown", "dkim": "unknown", "dmarc": "unknown"}
    top = email.header("authentication-results")
    for method, result in _AUTH.findall(top or ""):
        method, result = method.lower(), result.lower()
        # A message may carry several DKIM signatures; one valid signature is enough.
        if verdicts[method] == "unknown" or result == "pass":
            verdicts[method] = result
    if verdicts["spf"] == "unknown":
        received = email.header("received-spf")
        if received and received.split():
            verdicts["spf"] = received.split()[0].strip(":;").lower()
    return verdicts


def analyze_headers(email: ParsedEmail) -> ModuleResult:
    name, sender, sender_domain = address_domain(email.header("from"))
    _, reply_to, reply_domain = address_domain(email.header("reply-to"))
    _, return_path, return_domain = address_domain(email.header("return-path"))
    auth = parse_authentication(email)
    details = {
        "from": email.header("from") or "",
        "from_address": sender,
        "reply_to": reply_to,
        "return_path": return_path,
        **auth,
        "dkim_signature_present": email.header("dkim-signature") is not None,
    }
    findings: list[Finding] = []

    def add(code: str, severity: str, title: str, points: int, detail: str = "") -> None:
        findings.append(Finding(code, severity, title, detail, points))

    known_auth = [v for v in auth.values() if v != "unknown"]
    if not sender and not known_auth:
        note = Finding(
            "no_headers",
            "info",
            "Değerlendirilebilecek başlık bilgisi yok",
            "Eksik başlık phishing kanıtı sayılmaz; modül skora katılmaz.",
        )
        return ModuleResult("header", False, 0.0, [note], details)

    if sender_domain and reply_domain and reply_domain != sender_domain:
        points = 30 if reply_domain in _FREE_MAIL and sender_domain not in _FREE_MAIL else 20
        add(
            "reply_to_mismatch",
            "medium",
            "Gönderen adresi ile Reply-To adresi uyuşmuyor",
            points,
            f"From: {sender_domain} → Reply-To: {reply_domain}",
        )
    if sender_domain and return_domain and return_domain != sender_domain:
        # Normal for newsletters and mailing lists, hence the low weight.
        add(
            "return_path_mismatch",
            "low",
            "Return-Path alan adı gönderenden farklı",
            8,
            f"From: {sender_domain} → Return-Path: {return_domain}",
        )
    if name and sender_domain:
        shown = _EMAIL.search(name)
        if shown and address_domain(shown.group(0))[2] != sender_domain:
            add(
                "display_name_address",
                "high",
                "Görünen adda farklı bir e-posta adresi yazıyor",
                40,
                f"{shown.group(0)} ≠ {sender}",
            )
        words = set(re.findall(r"[a-z0-9]+", name.lower()))
        squashed = "".join(re.findall(r"[a-z0-9]+", name.lower()))
        for brand, official in BRANDS.items():
            named = brand in words or (len(brand) >= 8 and brand in squashed)
            if named and sender_domain not in official and brand not in sender_domain.split("."):
                add(
                    "display_name_brand",
                    "high",
                    "Gönderen adı bir markayı taklit ediyor olabilir",
                    40,
                    f"“{name}” adı {sender_domain} alan adından gönderilmiş",
                )
                break
    if sender:
        abuse = detect_brand_abuse(sender.rsplit("@", 1)[-1])
        if abuse:
            add(
                "sender_brand_abuse",
                "high",
                "Gönderen alan adı bilinen bir markaya benziyor",
                45,
                f"{sender_domain} → {abuse[1]}",
            )

    unverified = []
    for method in ("spf", "dkim", "dmarc"):
        verdict = auth[method]
        points = _FAIL_POINTS.get((method, verdict), 0)
        if points:
            add(
                f"{method}_fail",
                "high" if points >= 30 else "medium",
                f"{method.upper()} doğrulaması başarısız",
                points,
                f"Sonuç: {verdict}",
            )
        elif verdict == "pass":
            findings.append(
                Finding(
                    f"{method}_pass",
                    "info",
                    f"{method.upper()} doğrulaması başarılı",
                    "Alan adını doğrular, içeriğin iyi niyetli olduğunu göstermez.",
                )
            )
        else:
            unverified.append(method.upper())
    if unverified:
        findings.append(
            Finding(
                "auth_unverified",
                "info",
                f"{', '.join(unverified)} bilgisi yok veya doğrulanamadı",
                "Bu durum tek başına phishing kanıtı sayılmaz ve skoru etkilemez.",
            )
        )
    findings.sort(key=lambda f: -f.points)
    return ModuleResult("header", True, combine_points([f.points for f in findings]), findings, details)
