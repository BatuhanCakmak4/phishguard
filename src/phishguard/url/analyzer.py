"""Offline URL risk analysis, independent from the text model.

Every rule looks only at the characters of the link. Nothing is resolved, fetched or
expanded, so analysing a message never tells the attacker that it was opened.
"""

from __future__ import annotations

import ipaddress
import re
import unicodedata
from dataclasses import asdict
from functools import lru_cache
from urllib.parse import SplitResult, unquote, urlsplit

import tldextract

from ..schemas import Finding, Link, ModuleResult, combine_points
from .brands import BRANDS, RISKY_TLDS, SHORTENERS

# suffix_list_urls=() keeps tldextract offline: it uses the list bundled with the package.
_extract = tldextract.TLDExtract(suffix_list_urls=(), cache_dir=None)

_SENSITIVE = re.compile(
    r"log-?in|sign-?in|verif|account|secur|update|confirm|password|passwd|credential|"
    r"banking|wallet|billing|payment|unlock|suspend|recover|webscr|giris|dogrula|hesap|odeme",
    re.I,
)
# Domains that belong to one company. Hosting platforms stay out: anyone can get an address there.
_HOSTING = {"onmicrosoft.com", "sharepoint.com", "azure.com", "googleapis.com", "amazonaws.com"}
_OWN_SITES = {domain for official in BRANDS.values() for domain in official} - _HOSTING
_DOMAIN_IN_TEXT = re.compile(r"(?:https?://)?((?:[\w-]+\.)+[a-z]{2,24})(?:[/:?#]\S*)?", re.I)
_REDIRECT = re.compile(
    r"[?&](?:url|u|redirect|redirect_uri|next|target|dest|goto|link)=https?(?::|%3a)", re.I
)
_HOMOGLYPHS = str.maketrans(
    {
        "0": "o",
        "1": "l",
        "3": "e",
        "4": "a",
        "5": "s",
        "7": "t",
        "8": "b",
        "$": "s",
        "а": "a",
        "е": "e",
        "о": "o",
        "р": "p",
        "с": "c",
        "у": "y",
        "х": "x",
        "і": "i",
        "ı": "i",
        "ӏ": "l",
        "ո": "n",
        "α": "a",
        "ο": "o",
        "ν": "v",
    }
)
_DANGEROUS_EXT = re.compile(r"\.(?:exe|scr|js|vbs|bat|cmd|jar|apk|msi|hta|iso|img|lnk|ps1)$", re.I)


@lru_cache(maxsize=20_000)
def registered_domain(host: str) -> str:
    """example.co.uk for mail.example.co.uk; the host itself when there is no public suffix."""
    host = host.strip(".").lower()
    return _extract(host).top_domain_under_public_suffix or host


def _split(url: str) -> SplitResult | None:
    candidate = url if re.match(r"[a-z][a-z0-9+.-]*:", url, re.I) else "http://" + url.lstrip("/")
    try:
        parts = urlsplit(candidate)
        _ = parts.port, parts.hostname
        return parts
    except ValueError:
        return None


def _as_ip(host: str) -> str | None:
    """Recognise dotted, IPv6, and also decimal/hex/octal integer forms such as 0x7f000001."""
    try:
        return str(ipaddress.ip_address(host))
    except ValueError:
        pass
    pieces = host.split(".")
    if 1 <= len(pieces) <= 4 and all(re.fullmatch(r"0x[0-9a-f]+|\d+", p) for p in pieces):
        try:
            numbers = [
                int(p, 16 if p.startswith("0x") else 8 if len(p) > 1 and p[0] == "0" else 10) for p in pieces
            ]
            value = 0
            for number in numbers[:-1]:
                if number > 255:
                    return None
                value = value * 256 + number
            tail_bytes = 5 - len(numbers)
            if numbers[-1] >= 256**tail_bytes:
                return None
            return str(ipaddress.ip_address(value * 256**tail_bytes + numbers[-1]))
        except ValueError:
            return None
    return None


def _to_unicode(host: str) -> str:
    try:
        return host.encode("ascii").decode("idna")
    except (UnicodeError, ValueError):
        return host


def _skeleton(label: str) -> str:
    """Map look-alike characters to one form, so paypa1 and раypal both become paypal."""
    folded = unicodedata.normalize("NFKD", label.lower()).translate(_HOMOGLYPHS)
    folded = "".join(ch for ch in folded if not unicodedata.combining(ch))
    return folded.replace("rn", "m").replace("vv", "w")


def edit_distance(a: str, b: str) -> int:
    """Damerau-Levenshtein (adjacent transposition counts as one edit)."""
    before: list[int] = []
    previous = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        current = [i]
        for j, cb in enumerate(b, 1):
            cost = min(previous[j] + 1, current[-1] + 1, previous[j - 1] + (ca != cb))
            if i > 1 and j > 1 and ca == b[j - 2] and a[i - 2] == cb:
                cost = min(cost, before[j - 2] + 1)
            current.append(cost)
        before, previous = previous, current
    return previous[-1]


@lru_cache(maxsize=20_000)
def detect_brand_abuse(host: str) -> tuple[str, str] | None:
    """Return (kind, brand) when a host imitates a brand it does not belong to."""
    domain = registered_domain(host)
    if any(domain in official for official in BRANDS.values()):
        return None
    ext = _extract(host)
    raw_label = ext.domain.lower()
    label = _to_unicode(raw_label)
    skeleton = _skeleton(label)
    for brand in BRANDS:
        # Regional sites such as amazon.nl: same name, plain country suffix, not a look-alike.
        if raw_label == brand and re.fullmatch(r"(?:com?\.)?[a-z]{2}", ext.suffix):
            return None
        if skeleton == brand and label != brand:
            return "lookalike", brand
        words = [w for w in re.split(r"[-_]", label) if w]
        if len(words) > 1 and any(w == brand or _skeleton(w) == brand for w in words):
            return "embedded", brand
        if len(brand) >= 6 and brand in skeleton and skeleton != brand:
            return "embedded", brand
        if len(brand) >= 6 and label != brand and edit_distance(skeleton, brand) == 1:
            return "lookalike", brand
        sub = [w for w in re.split(r"[.\-_]", ext.subdomain.lower()) if w]
        if any(_skeleton(_to_unicode(w)) == brand for w in sub):
            return "subdomain", brand
    return None


def analyze_link(link: Link) -> dict:
    """Score a single link and explain every point it received."""
    url = link.url
    findings: list[Finding] = []

    def add(code: str, severity: str, title: str, points: int, detail: str = "") -> None:
        findings.append(Finding(code, severity, title, detail, points))

    parts = _split(url)
    features: dict = {"length": len(url)}
    if parts is None or (not parts.hostname and parts.scheme in ("http", "https")):
        add("malformed_url", "medium", "Bozuk veya çözümlenemeyen URL", 25)
        return _pack(link, "", "", features, findings)

    scheme = parts.scheme.lower()
    if scheme in ("javascript", "data", "vbscript", "file"):
        add("dangerous_scheme", "high", f"Tehlikeli bağlantı türü: {scheme}:", 70)
        return _pack(link, "", "", features | {"scheme": scheme}, findings)
    if not parts.hostname:
        return _pack(link, "", "", features | {"scheme": scheme}, findings)

    host = parts.hostname.rstrip(".").lower()
    ip = _as_ip(host)
    ext = _extract(host)
    domain = ip or registered_domain(host)
    subdomains = [] if ip else [p for p in ext.subdomain.split(".") if p and p != "www"]
    path = unquote(parts.path + ("?" + parts.query if parts.query else ""))
    features |= {
        "scheme": scheme,
        "https": scheme == "https",
        "has_scheme": "://" in url,
        "is_ip": bool(ip),
        "subdomain_count": len(subdomains),
        "tld": ext.suffix,
        "hyphens": host.count("-"),
        "digits": sum(c.isdigit() for c in host),
    }

    if ip:
        add("ip_host", "high", "Alan adı yerine IP adresi kullanılıyor", 50, ip)
    if len(url) > 150:
        add("very_long_url", "low", "Çok uzun URL", 5, f"{len(url)} karakter")
    elif len(url) > 90:
        add("long_url", "low", "Uzun URL", 3, f"{len(url)} karakter")
    if scheme == "http" and "://" in url:
        add("no_https", "low", "Bağlantı HTTPS kullanmıyor", 8)
    elif scheme == "https":
        findings.append(
            Finding(
                "https_note",
                "info",
                "HTTPS kullanıyor",
                "HTTPS tek başına güven göstergesi değildir; skoru düşürmez.",
            )
        )
    if domain in SHORTENERS or host in SHORTENERS:
        add("shortener", "medium", "URL kısaltma servisi gerçek hedefi gizliyor", 30, domain)
    if parts.username is not None:
        add("userinfo", "high", "URL içinde '@' ile gerçek alan adı gizleniyor", 50, f"Gerçek hedef: {host}")
    if parts.port and parts.port not in (80, 443):
        add("odd_port", "medium", "Standart dışı port", 15, str(parts.port))
    if "xn--" in host or any(ord(c) > 127 for c in host):
        add("idn_host", "medium", "Alan adında ASCII dışı (IDN/punycode) karakterler", 25, _to_unicode(host))
    if len(subdomains) >= 3:
        add("many_subdomains", "medium", "Olağan dışı sayıda alt alan adı", 20, host)
    if not ip and ext.suffix.split(".")[-1] in RISKY_TLDS:
        add("risky_tld", "low", "Kötüye kullanımın sık görüldüğü alan adı uzantısı", 15, "." + ext.suffix)
    label = ext.domain
    if not ip and (label.count("-") >= 3 or (len(label) >= 8 and sum(c.isdigit() for c in label) >= 4)):
        add("odd_domain", "low", "Olağan dışı alan adı yapısı", 15, domain)
    if not ip and not ext.suffix:
        add("no_public_suffix", "low", "Alan adının geçerli bir uzantısı yok", 15, host)

    abuse = None if ip else detect_brand_abuse(host)
    if abuse:
        kind, brand = abuse
        title, points = {
            "lookalike": ("Bilinen bir markaya benzeyen sahte alan adı", 60),
            "embedded": ("Resmî olmayan alan adında marka adı geçiyor", 45),
            "subdomain": ("Marka adı yalnızca alt alan adında kullanılıyor", 45),
        }[kind]
        add(f"brand_{kind}", "high", title, points, f"{host} → taklit edilen marka: {brand}")

    if domain in _OWN_SITES:
        pass  # accounts.google.com is where the real sign-in page lives.
    elif _SENSITIVE.search(host):
        add("sensitive_host", "medium", "Alan adında oturum/hesap/ödeme çağrışımlı kelime", 20, host)
    elif _SENSITIVE.search(path):
        add("sensitive_path", "low", "URL yolunda oturum/hesap/ödeme çağrışımlı kelime", 5)
    if _REDIRECT.search(url):
        add("open_redirect", "medium", "URL başka bir adrese yönlendirme içeriyor", 20)
    if len(re.findall(r"%[0-9a-f]{2}", url, re.I)) >= 10 or re.search(r"[\u200b-\u200f\u202a-\u202e]", url):
        add("obfuscated", "medium", "Yoğun kodlama veya görünmez karakterler", 20)
    if _DANGEROUS_EXT.search(parts.path):
        add("dangerous_file", "high", "Bağlantı çalıştırılabilir bir dosyaya gidiyor", 40)

    if link.text:
        shown = _DOMAIN_IN_TEXT.fullmatch(link.text.strip())
        if shown and _extract(shown.group(1)).suffix:
            shown_domain = registered_domain(shown.group(1))
            if shown_domain != domain:
                add(
                    "text_mismatch",
                    "high",
                    "Görünen adres ile gerçek adres farklı",
                    50,
                    f"Görünen: {shown_domain} → gerçek: {domain}",
                )
    return _pack(link, host, domain, features, findings)


def _pack(link: Link, host: str, domain: str, features: dict, findings: list[Finding]) -> dict:
    return {
        "url": link.url,
        "text": link.text,
        "host": host,
        "domain": domain,
        "features": features,
        "score": combine_points([f.points for f in findings]),
        "findings": [asdict(f) for f in findings],
    }


def analyze_urls(links: list[Link]) -> ModuleResult:
    """The riskiest link decides: one bad link is enough to make an e-mail dangerous."""
    results = sorted((analyze_link(link) for link in links), key=lambda r: -r["score"])
    if not results:
        note = Finding(
            "no_urls",
            "info",
            "E-postada bağlantı bulunamadı",
            "Bu, e-postanın güvenli olduğu anlamına gelmez; modül skora katılmaz.",
        )
        return ModuleResult("url", False, 0.0, [note], {"urls": []})
    summary: dict[str, Finding] = {}
    for result in results:
        for item in result["findings"]:
            if item["points"] and item["code"] not in summary:
                detail = item["detail"] or result["host"]
                summary[item["code"]] = Finding(**(item | {"detail": detail}))
    ordered = sorted(summary.values(), key=lambda f: -f.points)
    return ModuleResult("url", True, results[0]["score"], ordered, {"urls": results})
