"""The extension's JavaScript analysis has to give the same result as the Python version."""

import json
import random
import re
import shutil
import subprocess
from pathlib import Path

import pytest
from scripts import build_extension

from phishguard import config
from phishguard.content.preprocessing import (
    detect_language,
    normalize,
    normalize_turkish,
    tokenize,
    tokenize_turkish,
)
from phishguard.detector import Detector
from phishguard.parsing import _merge_links
from phishguard.schemas import Link, ParsedEmail
from phishguard.url.analyzer import analyze_link, detect_brand_abuse, registered_domain
from phishguard.url.extractor import extract_urls_from_text

ROOT = Path(__file__).parents[1]
pytestmark = pytest.mark.skipif(shutil.which("node") is None, reason="needs Node.js")

TEXTS = [
    "Urgent action required: verify your account within 24 hours or it will be suspended. Click here now.",
    "Hi team, the meeting notes are attached. Let me know what you think before Friday, thanks.",
    "You have a new Credly account. If you prefer not to receive emails like this, you may unsubscribe.",
    "Your parcel is on its way. Track it at https://www.dhl.com/track?id=81 or call +90 (212) 555 12 34.",
    "Merhaba, geçen toplantının notlarını ekledim. Görüşlerinizi cuma gününden önce yazın.",
    "HESABINIZ ASKIYA ALINDI! Kimliğinizi doğrulamak için hemen buraya tıklayın. Acil: 24 saat içinde",
    "ACİL ödeme: şifrenizi yenileyin, KAZANDINIZ, İstanbul Iğdır ısı İSİM",
    "Pay $1,200.50 or 300 USD, 45 TL or €99 by 12/05/2026 to ali.veli+x@example.co.uk",
    "ｆｕｌｌｗｉｄｔｈ ver\u200bify y\u00adour acc\u2060ount don’t ‘quote’ ½ ² x² Ⅷ naïve café e\u0301",
    "ΟΔΥΣΣΕΥΣ Straße ﬁle ĳ ǅ 中文 字符 кириллица пароль العربية १२३ 42nd a1b2 _under_score_",
    "Visit www.example.com, paypa1.com/login. Or (see http://a.example/x_(y)) hxxp://evil[.]example/a",
    "password has expired; payment failed: unpaid invoice!! claim your gift card, you have been selected",
    "Sayin musterimiz, hesabiniz icin yeni bir bildirim olusturuldu. Kart bilgileriniz guncellenmelidir.",
    "Siparişiniz kargoya verildi. İYİ GÜNLER! Takip: www.example.com.tr Tüm hakları saklıdır © 2026",
    "Sua conta foi bloqueada hoje por motivos de segurança, confirme seus dados agora mesmo por favor",
    "Verify! " + "😀 party " * 30 + "unsubscribe " + "😀 more " * 30 + ". Your account, opt-out",
    "Listeden çıkmak için tıklayın\nE-mail preferences | View this email in your browser\nHesabınız hazır",
    "",
    "ok",
    "\x1c tab\tnew\nline\x85next\u2028sep\u3000wide",
]
LINKS = [
    ("https://www.paypal.com/signin", "PayPal"),
    ("http://paypal.com.account-verify.example.xyz/login", "www.paypal.com/login"),
    ("https://paypa1.com", None),
    ("http://раypal.com/", "paypal.com"),
    ("http://xn--pypal-4ve.com/login", None),
    ("https://xn--mnchen-3ya.de/", "münchen.de"),
    ("https://xn--zzzz99999-/", None),
    ("http://192.168.4.7/login", None),
    ("http://0x7f000001/", None),
    ("http://2130706433/", None),
    ("http://0177.0.0.1/", None),
    ("http://09.1.1.1/", None),
    ("http://1.2.3/", None),
    ("http://[2001:DB8:0:0::1]:8080/a", None),
    ("http://[zz]/", None),
    ("https://paypal.com@evil.example/%70%61ssword", None),
    ("https://user:pw@host.example:99999/", None),
    ("https://host.example:abc/", None),
    ("https://host.example:/", None),
    ("https://amazon.nl/", None),
    ("https://amazon.co.jp/ap/signin", None),
    ("https://amazon-destek.com.tr", None),
    ("https://secure.garantibbva.com.tr.guncelle.top", "garantibbva.com.tr"),
    ("https://bit.ly/3xYz", None),
    ("https://a.b.c.d.example.com/fatura.exe", None),
    ("https://example.com/r?url=https%3A%2F%2Fevil.example", None),
    ("https://example.com/r?next=https://evil.example#frag?x=1", None),
    ("https://example.com/" + "%41" * 12, None),
    ("https://example.com/" + "a" * 80, None),
    ("https://example.com/%ff%fe/ho%C5%9Fgeldin", None),
    ("https://example.com/" + "😀" * 40, None),
    ("javascript:alert(1)", None),
    ("data:text/html,x", None),
    ("http:///nohost", None),
    ("www.city.kawasaki.jp", None),
    ("https://a.b.kobe.jp/x", None),
    ("https://foo.ck", None),
    ("https://www.ck/x", None),
    ("https://localhost/x", None),
    ("https://my-long-odd-name.example.co.uk/", None),
    ("https://promo20261234.click", None),
    ("https://rnicrosoft.com", None),
    ("https://micorsoft.com/account", None),
    ("https://user.github.io/x", "github.io"),
    ("//example.com/x", None),
    ("https://exa\nmple.com/pa\tth", None),
    ("https://EXAMPLE.com./A", "Example.com"),
    ("https://example。com/x", None),
    ("https://example.com/\u200bx", None),
    ("ftp://files.example.com/a.zip", None),
    ("tel-link", "call us"),
    ("https://şirket.com.tr/giriş", "şirket.com.tr"),
]
SENDERS = [
    "Credly <admin@credly.com>",
    '"PayPal Support" <help@evil.example>',
    '"Ali \\"X\\" Veli" <ali@example.com>',
    '"info@paypal.com" <x@evil.example>',
    "bare@example.com.tr",
    "DHL Express <noreply@dhl-kargo.top>",
    "",
    "only a name",
]
AUTH = [
    None,
    "mx.google.com; dkim=pass header.i=@a.com; spf=softfail (x) smtp.mailfrom=b.com; dmarc=fail (p=NONE)",
    "mx.google.com; spf=pass smtp.mailfrom=a.com; dkim=fail; dkim=pass header.i=@c.com; dmarc=pass",
]


RENT = """Merhaba,
Şubat ayı Kira bedeli olan 18.500 TL tutarındaki ödemeyi ayın beşine kadar aşağıdaki
hesaba yapmanızı rica ederim.
IBAN: TR12 0001 2345 6789 0123 4567 89
Teşekkür ederim.
Saygılarımla,
Kemal"""
LANDLORD = "Selin Aydın <selin.aydin@example.com>"
FREE = "https://ev.ornek-sayfa.workers.dev/#ust"


def run(**payload) -> dict:
    process = subprocess.run(
        ["node", str(ROOT / "tests" / "engine_runner.mjs")],
        input=json.dumps(payload),
        capture_output=True,
        text=True,
        encoding="utf-8",
        timeout=60,
    )
    assert process.returncode == 0, process.stderr
    return json.loads(process.stdout)


def close(a, b, path="") -> None:
    """Compare nested results; numbers may differ in the last printed digit."""
    if isinstance(a, dict):
        a, b = ({k: v for k, v in sorted(x.items(), key=lambda i: i[0] == "score")} for x in (a, b))
    if isinstance(a, dict) and isinstance(b, dict):
        assert a.keys() == b.keys(), path
        for key in a:
            close(a[key], b[key], f"{path}/{key}")
    elif isinstance(a, list) and isinstance(b, list):
        assert len(a) == len(b), f"{path}: {a} != {b}"
        for i, pair in enumerate(zip(a, b, strict=True)):
            close(*pair, f"{path}/{i}")
    elif isinstance(a, int | float) and isinstance(b, int | float):
        assert a == pytest.approx(b, abs=0.11 if path.endswith(("share", "/score")) else 0.0011), path
    else:
        assert a == b, path


def test_generated_files_are_current(tmp_path):
    build_extension.build(tmp_path)
    models = [f"data/model-{language}.json" for language in config.MODEL_FILES]
    for name in (*models, *(f"shared/{n}" for n in build_extension.SHARED)):
        same = (tmp_path / name).read_bytes() == (ROOT / "extension" / name).read_bytes()
        assert same, f"extension/{name} is old: run python scripts/build_extension.py"

    def rules(folder: Path) -> dict:
        text = (folder / "data" / "rules.js").read_text(encoding="utf-8")
        data = json.loads(re.search(r"export default (.*);\n$", text, re.S).group(1))
        data.pop("suffixes")  # changes with every tldextract release
        return data

    assert rules(tmp_path) == rules(ROOT / "extension"), "run python scripts/build_extension.py"


def test_text_is_split_the_same_way():
    ours, words = run(texts=TEXTS), [tokenize(normalize(t)) for t in TEXTS]
    assert ours["tokens"] == words
    assert ours["turkish"] == [tokenize_turkish(normalize_turkish(t)) for t in TEXTS]
    assert ours["languages"] == [detect_language(w) for w in words]


def test_links_get_the_same_findings():
    ours = run(links=LINKS)["links"]
    for (url, text), result in zip(LINKS, ours, strict=True):
        close(analyze_link(Link(url, text)), result, url)


def test_hosts_get_the_same_domain_and_brand():
    hosts = [h for url, _ in LINKS if (h := re.sub(r"^\w+://|[/:@?#].*$", "", url).strip().lower())]
    expected = [[registered_domain(h), list(a) if (a := detect_brand_abuse(h)) else None] for h in hosts]
    assert run(hosts=hosts)["hosts"] == expected


def test_everyday_messages_get_the_same_result():
    lines = (ROOT / "benchmarks" / "everyday.jsonl").read_text(encoding="utf-8").splitlines()
    detector, mails = Detector.load(), [json.loads(line) for line in lines]
    messages, expected = [], []
    for mail in mails:
        subject, body = mail["subject"].strip(), mail["body"]
        messages.append({"subject": subject, "body": body, "anchors": [], "headers": {}})
        expected.append(detector.analyze(ParsedEmail(subject, body, extract_urls_from_text(body), {})))
    languages = set()
    for i, (ours, theirs) in enumerate(zip(run(messages=messages)["results"], expected, strict=True)):
        (
            ours.pop("company"),
            ours.pop("trusted"),
            ours.pop("clipped"),
            ours.pop("supplier"),
            theirs.pop("disclaimer"),
        )
        languages.add(ours["modules"]["content"]["details"]["language"])
        close(json.loads(json.dumps(theirs)), ours, f"mail {i}")
    assert languages == {"en", "tr"}


def test_whole_messages_get_the_same_result():
    detector, rng, messages, expected = Detector.load(), random.Random(7), [], []
    for i in range(120):
        subject = rng.choice(TEXTS)[:60].strip()
        body = "\n".join(rng.sample(TEXTS, rng.randint(1, 4)))
        anchors = [link for link in rng.sample(LINKS, rng.randint(0, 3)) if link[0] != "tel-link"]
        headers = {}
        for name, value in (
            ("subject", subject),
            ("from", rng.choice(SENDERS)),
            ("reply-to", rng.choice([*SENDERS, "", ""])),
            ("return-path", rng.choice(["", "<bounce@mail.example.com>"])),
            ("authentication-results", AUTH[i % 3]),
        ):
            if value:
                headers[name] = [value]
        messages.append(
            {
                "subject": subject,
                "body": body,
                "anchors": [{"url": u, "text": t} for u, t in anchors],
                "headers": headers,
            }
        )
        own = [Link(re.sub(r"[\t\r\n]", "", u), t) for u, t in anchors]
        links = _merge_links(own, extract_urls_from_text(body))
        expected.append(detector.analyze(ParsedEmail(subject, body, links, headers)))
    for i, (ours, theirs) in enumerate(zip(run(messages=messages)["results"], expected, strict=True)):
        assert ours.pop("company") is None and ours.pop("trusted") is None and ours.pop("supplier") is None
        assert ours.pop("clipped") is False
        theirs.pop("disclaimer")
        close(json.loads(json.dumps(theirs)), ours, f"message {i}")


def test_every_finding_has_an_english_text():
    other = {"reply-to": ["x@reply.example"], "return-path": ["<b@bounce.example>"]}
    senders = [{"from": [s]} | other for s in SENDERS]
    auth = [{"from": ["a@b.com"], "authentication-results": [a]} for a in AUTH if a]
    company = [{"from": [s]} for s in ("a@firma-x.com", "a@firma.net", "firma.com.tr <a@b.com>")]
    company.append({"from": ["a@firma.com.tr"], "authentication-results": ["mx.google.com; dmarc=fail"]})
    messages = [
        {"subject": "", "body": body, "anchors": [], "headers": headers, "company": ["firma.com.tr"]}
        for body, headers in zip(TEXTS * 2, [*senders, *auth, *company, *[{}] * len(TEXTS)], strict=False)
    ]
    anchors = [{"url": u, "text": t} for u, t in [*LINKS, ("https://firma-giris.com/", None)]]
    files = ["a.pdf.exe", "a.exe", "a.html", "a.docm"]
    listed = ["paypa1.com"]
    messages.append({**messages[0], "anchors": anchors, "attachments": files, "sites": listed})
    pay = {"subject": "", "body": RENT.replace("Kira", "IBAN değişti. Kira"), "headers": {"from": [LANDLORD]}}
    # One message for each finding about a supplier, and the link.
    for sender in ("a@tedarikci-x.com", "a@tedarikci.net", "Tedarikci <a@b.com>", "a@tedarikci.com.tr"):
        headers = {"from": [sender], "authentication-results": ["mx.google.com; dmarc=fail"]}
        link = [{"url": "https://tedarikci-giris.com/", "text": None}]
        mail = {"subject": "", "body": "", "headers": headers, "anchors": link}
        messages.append(mail | {"suppliers": ["tedarikci.com.tr"]})
    messages.append(pay | {"anchors": [{"url": FREE, "text": None}], "isNew": True, "spam": True})
    findings = [
        finding
        for result in run(messages=messages)["results"]
        for module in result["modules"].values()
        for part in [module, *module["details"].get("urls", [])]
        for finding in part["findings"]
    ]
    assert len({f["code"] for f in findings}) > 45
    titles = sorted({f["title"] for f in findings})
    same = [a for a, b in zip(titles, run(english=titles)["english"], strict=True) if a == b]
    assert same == []
    # Details can quote the message, so only their fixed Turkish parts are checked.
    details = sorted({re.sub("“[^”]*”", "“x”", f["detail"]) for f in findings})
    fixed = "imza|gerçek|taklit|karakter|Sonuç|adı |adıyla|modül|skoru|içeriğin"
    assert [d for d in run(english=details)["english"] if re.search(fixed, d)] == []


# --- Company domains exist only in the extension ---

NOTICE = "Your account was created. Please verify your account now and update your password: click here"
PASS = "mx.google.com; dkim=pass header.i=@firma.com.tr header.s=s1; spf=pass smtp.mailfrom=firma.com.tr; "
PASS += "dmarc=pass (p=REJECT sp=REJECT dis=NONE) header.from=firma.com.tr"


def company(sender, auth=None, anchors=(), domains=("firma.com.tr",)):
    headers = {"from": [sender]} | ({"authentication-results": [auth]} if auth else {})
    message = {"subject": "", "body": NOTICE, "headers": headers, "company": list(domains)}
    return run(messages=[message | {"anchors": [{"url": u, "text": t} for u, t in anchors]}])["results"][0]


def test_verified_company_sender_lowers_the_score_clearly():
    before = company("IT <it@firma.com.tr>", PASS, domains=())
    after = company("IT <it@firma.com.tr>", PASS)
    assert before["category"] == "Phishing" and after["category"] == "Legitimate"
    assert after["company"] == {"status": "verified", "domain": "firma.com.tr"}
    assert after["score"] < before["score"] / 2


def test_strong_link_warning_survives_a_verified_sender():
    link = [("http://paypal.com.evil.example/login", "www.paypal.com")]
    result = company("IT <it@firma.com.tr>", PASS, link)
    assert result["company"]["status"] == "verified" and result["category"] == "Phishing"


@pytest.mark.parametrize(
    "auth",
    [
        None,
        # Passed, but for somebody else's domain.
        "mx.google.com; dkim=pass header.i=@evil.example; spf=pass smtp.mailfrom=evil.example",
        "mx.google.com; dkim=pass header.i=@firma.com.tr.evil.example",
        "mx.google.com; spf=pass (evil dkim=pass header.i=@firma.com.tr) smtp.mailfrom=evil.example",
        # Not written by Gmail.
        PASS.replace("mx.google.com", "mail.evil.example"),
        "mx.google.com; dmarc=pass header.from=mail.firma.com.tr",
    ],
)
def test_unverified_company_address_earns_nothing(auth):
    result = company("IT <it@firma.com.tr>", auth)
    assert result["company"]["status"] == "unverified"
    assert result["score"] == company("IT <it@firma.com.tr>", auth, domains=())["score"]


@pytest.mark.parametrize(
    ("sender", "auth", "status"),
    [
        ("IT <it@firma.com.tr>", "mx.google.com; spf=fail; dmarc=fail header.from=firma.com.tr", "forged"),
        ("IT <it@firma-destek.com>", None, "lookalike"),
        ("IT <it@firma.com.co>", None, "lookalike"),
        ("it@firma.com.tr <x@example.com>", None, "lookalike"),
        ("IT <it@firma.com.tr.example.com>", None, "lookalike"),
        ("IT <it@mail.firma.com.tr>", PASS, "related"),
        ("Ayşe <ayse@example.com>", None, "external"),
    ],
)
def test_other_senders(sender, auth, status):
    result, plain = company(sender, auth), company(sender, auth, domains=())
    assert result["company"]["status"] == status
    if status in ("forged", "lookalike"):
        assert result["score"] > plain["score"]
    else:
        assert result["score"] == plain["score"]


def test_links_to_company_lookalikes_raise_the_score():
    link = [("https://firma-giris.com/", None)]
    result = company("Ayşe <ayse@example.com>", None, link)
    assert "company_link" in [r["code"] for r in result["reasons"]]
    own = company("Ayşe <ayse@example.com>", None, [("http://portal.firma.com.tr/account", None)])
    assert own["modules"]["url"]["score"] == 0


def test_trusted_sender_counts_only_when_verified():
    def score(auth, sender="IT <it@firma.com.tr>"):
        headers = {"from": [sender], "authentication-results": [auth]}
        message = {"subject": "", "body": NOTICE, "headers": headers, "anchors": []}
        plain, trusted = run(messages=[message, message | {"trusted": ["it@firma.com.tr"]}])["results"]
        return plain["score"], trusted["score"], (trusted["trusted"] or {}).get("status")

    before, after, status = score(PASS)
    assert status == "verified" and after < before / 2
    before, after, status = score("mx.google.com; dmarc=fail header.from=firma.com.tr")
    assert status == "unverified" and after == before
    before, after, status = score(PASS, "Other <other@firma.com.tr>")
    assert status is None and after == before


def test_company_domain_input():
    good = ["@firma.com.tr", " Ali@Firma.com.tr ", "https://www.firma.com.tr/iletisim", "mail.firma.com.tr"]
    bad = ["gmail.com", "com.tr", "firma", "", "a b.com"]
    answers = run(domains=good + bad)["domains"]
    assert [a.get("domain") for a in answers] == ["firma.com.tr"] * 3 + ["mail.firma.com.tr"] + [None] * 5
    assert all(a["error"] for a in answers[4:])


# --- Attachments and the list of known phishing sites exist only in the extension ---


def with_files(names, **more):
    message = {"subject": "", "body": "", "headers": {}, "anchors": [], "attachments": names}
    return run(messages=[message | more])["results"][0]


@pytest.mark.parametrize(
    ("name", "code"),
    [
        ("fatura.pdf.exe", "attachment_disguised"),
        ("fatura.pdf          .exe", "attachment_disguised"),
        ("Ekstre.PDF.HTML", "attachment_disguised"),
        ("fatura.pdf.com", "attachment_disguised"),
        ("fatura\u202egpj.exe", "attachment_disguised"),
        ("kurulum.exe", "attachment_program"),
        ("kurulum.exe. ", "attachment_program"),
        ("belge.iso", "attachment_program"),
        ("ekstre.html", "attachment_page"),
        ("rapor.xlsm", "attachment_macro"),
        ("fatura.pdf", None),
        ("rapor.v2.docx", None),
        ("fotograflar.zip", None),
        ("example.com", None),
        ("html", None),
        ("", None),
    ],
)
def test_attachment_names(name, code):
    result = with_files([name])
    assert [r["code"] for r in result["reasons"]] == ([code] if code else [])
    category = {"attachment_page": "Suspicious", "attachment_macro": "Suspicious", None: "Unknown"}
    assert result["category"] == category.get(code, "Phishing")


def test_attachment_from_a_verified_colleague():
    mail = {"company": ["firma.com.tr"]}
    mail["headers"] = {"from": ["IT <it@firma.com.tr>"], "authentication-results": [PASS]}
    macro, program = (with_files([name], **mail)["score"] for name in ("rapor.xlsm", "kurulum.exe"))
    assert macro < 10 and program == 70


def test_listed_sites():
    sites = ["evil.example.com\nwww.bad.com\r\nBAD-CO.com.tr\nx.vercel.app\n40.70.42.104\n"]
    sites.append("sites.google.com\ns3.us-east-1.amazonaws.com\nbio.link\n111\nbad path.com\ncom.tr\n")
    expected = {
        "evil.example.com": "evil.example.com",
        "a.b.evil.example.com": "evil.example.com",
        "example.com": None,
        "notevil.example.com": None,
        "bad.com": "bad.com",
        "www.bad.com": "bad.com",
        "login.bad.com": "bad.com",
        "bad.com.example.net": None,
        "giris.bad-co.com.tr": "bad-co.com.tr",
        "other.com.tr": None,
        "x.vercel.app": "x.vercel.app",
        "vercel.app": None,
        "40.70.42.104": "40.70.42.104",
        "70.42.104": None,
        # Shared services stay out, although the list names them.
        "sites.google.com": None,
        "s3.us-east-1.amazonaws.com": None,
        "bio.link": None,
        "localhost": None,
    }
    assert dict(zip(expected, run(sites=sites, listed=list(expected))["listed"], strict=True)) == expected


def test_link_to_a_listed_site_is_phishing_even_from_a_verified_sender():
    mail = {"anchors": [{"url": "https://login.bad.com/x", "text": None}]}
    assert with_files([], **mail)["category"] != "Phishing"
    mail |= {"sites": ["bad.com"], "company": ["firma.com.tr"]}
    mail["headers"] = {"from": ["IT <it@firma.com.tr>"], "authentication-results": [PASS]}
    result = with_files([], **mail)
    assert result["category"] == "Phishing"
    assert ("listed_site", "bad.com") in [(r["code"], r["detail"]) for r in result["reasons"]]


# --- Payment requests and Gmail's spam folder exist only in the extension ---


def payment(body=RENT, sender=LANDLORD, link=None, **more):
    anchors = [{"url": link, "text": None}] if link else []
    message = {"subject": "", "body": body, "headers": {"from": [sender]}, "anchors": anchors}
    result = run(messages=[message | more])["results"][0]
    codes = {r["code"].removeprefix("payment_") for r in result["reasons"] if r["module"] == "payment"}
    return result, codes - {"request"}


def test_payment_signs_add_up():
    result, codes = payment(isNew=True, link=FREE)
    assert codes == {"other_name", "free_site", "new_sender"}
    assert result["category"] == "Suspicious"
    names = [r["detail"] for r in result["reasons"] if r["code"] == "payment_other_name"]
    assert names == ["Gönderen: Selin Aydın, imza: Kemal"]


@pytest.mark.parametrize("isNew", [False, True])
def test_real_landlord_is_not_flagged(isNew):
    result, codes = payment(sender="Kemal Usta <kemal@example.com>", isNew=isNew)
    assert codes == ({"new_sender"} if isNew else set())
    assert result["category"] == "Legitimate"


INVOICE = """Dear customer,
Please pay the invoice of €420 by 5 March to our bank account.
IBAN DE12 3456 7890 1234 5678 90
{}
Kind regards,
Laura Klein
Accounts"""


@pytest.mark.parametrize(
    ("body", "sender", "codes"),
    [
        (INVOICE.format(""), "Laura Klein <laura@supplier.example>", set()),
        # A company or a department is not a person whose name could differ.
        (INVOICE.format(""), "Supplier Ltd <billing@supplier.example>", set()),
        (INVOICE.format(""), "Finance Team <billing@supplier.example>", set()),
        (INVOICE.format(""), "LK <laura.klein@supplier.example>", set()),
        (INVOICE.format(""), "Mark Stone <mark@supplier.example>", {"other_name"}),
        (
            INVOICE.format("Our bank account has changed."),
            "Laura Klein <l@supplier.example>",
            {"new_account"},
        ),
        (RENT.replace("Kemal", "SELİN"), "Selin Aydın <x@example.com>", set()),
        (RENT.replace("Saygılarımla,\nKemal", "Selin yazdı:\n> x"), LANDLORD, set()),
        # The name below a quoted message is the reader's own.
        (RENT.replace("Teşekkür", "3 Şub tarihinde Ali Veli şunu yazdı:\nTeşekkür"), LANDLORD, set()),
    ],
)
def test_payment_names_and_accounts(body, sender, codes):
    result, found = payment(body, sender)
    assert found == codes
    score = result["modules"].get("payment", {}).get("score", 0)
    assert score == (32 if codes == {"new_account"} else 10 if codes else 0)


@pytest.mark.parametrize(
    "body",
    [
        "Ödemeniz alındı, teşekkürler.\nIBAN: TR12 0001 2345 6789 0123 4567 89",
        "Toplantı notlarını cuma gününe kadar gönderin.\nIBAN: TR12 0001 2345 6789 0123 4567 89",
        "Kira ödemesini ayın beşine kadar yapın.",
        "Your payment was received.\nIBAN DE12 3456 7890 1234 5678 90",
    ],
)
def test_no_payment_request(body):
    assert "payment" not in payment(body, isNew=True, link=FREE)[0]["modules"]


def test_changed_account_from_a_verified_colleague_stays_a_warning():
    mail = {"sender": "Selin Aydın <selin@firma.com.tr>", "company": ["firma.com.tr"]}
    mail["headers"] = {"from": [mail["sender"]], "authentication-results": [PASS]}
    assert payment(link=FREE, **mail)[0]["category"] == "Legitimate"
    assert payment("IBAN değişti.\n" + RENT, **mail)[0]["category"] == "Suspicious"


def test_spam_folder_counts():
    mail = {"body": "Perşembe günkü toplantının notlarını ekledim, görüşmek üzere."}
    assert payment(**mail)[0]["category"] == "Legitimate"
    result, _ = payment(**mail, spam=True)
    assert result["category"] == "Suspicious" and "gmail_spam" in [r["code"] for r in result["reasons"]]
    assert payment(spam=True, isNew=True, link=FREE)[0]["category"] == "Phishing"


# --- Suppliers and the administrator's settings exist only in the extension ---

SUPPLIERS = ["ozturklojistik.com.tr", "abc.com"]


def supplier(sender, body="Merhaba, ekteki belgeyi inceler misiniz?", auth=None, **more):
    headers = {"from": [sender]} | ({"authentication-results": [auth]} if auth else {})
    message = {"subject": "", "body": body, "headers": headers, "anchors": [], "suppliers": SUPPLIERS}
    result, plain = run(messages=[message | more, message | more | {"suppliers": []}])["results"]
    return result, plain


@pytest.mark.parametrize(
    ("sender", "auth", "status"),
    [
        ("A <a@ozturklojistik.com.tr>", None, "unverified"),
        ("A <a@mail.ozturklojistik.com.tr>", None, "unverified"),
        ("A <a@ozturklojistik.com.tr>", PASS.replace("firma.com.tr", "ozturklojistik.com.tr"), "verified"),
        ("A <a@ozturklojistik.com.tr>", "mx.google.com; dmarc=fail", "forged"),
        ("A <a@ozturk-lojistik.com>", None, "lookalike"),
        ("A <a@ozturkIojistik.com.tr>", None, "lookalike"),
        ("A <a@ozturklojistik.net>", None, "lookalike"),
        ("Öztürk Lojistik Muhasebe <ozturk123@gmail.com>", None, "lookalike"),
        ("ABC <abc@example.com>", None, None),  # too short to compare names
        ("Ayşe Öztürk <ayse@example.com>", None, None),
    ],
)
def test_supplier_senders(sender, auth, status):
    result, plain = supplier(sender, auth=auth)
    assert (result["supplier"] or {}).get("status") == status
    if status in ("forged", "lookalike"):
        assert result["category"] in ("Suspicious", "Phishing") and result["score"] > plain["score"]
    else:
        assert result["score"] == plain["score"]


def test_company_check_comes_before_the_supplier_check():
    result, _ = supplier("IT <it@firma.com.tr>", company=["firma.com.tr"], suppliers=["firma.com.tr"])
    assert result["company"]["status"] == "unverified" and result["supplier"] is None


def test_link_to_a_supplier_lookalike():
    link = [{"url": "https://ozturk-lojistik-odeme.com/", "text": None}]
    result, plain = supplier("A <a@example.com>", anchors=link)
    assert "supplier_link" in [r["code"] for r in result["reasons"]] and result["score"] > plain["score"]


@pytest.mark.parametrize(
    ("body", "flagged"),
    [
        ("IBAN'ımız değişti, yeni bilgiler ektedir.", True),
        ("Banka hesap bilgilerimiz güncellenmiştir. Ekte bulabilirsiniz.", True),
        ("IBAN numaramızı değiştirdik.", True),
        ("Ödemelerinizi bundan sonra yeni banka hesabımıza yapınız.", True),
        ("Our bank details have changed, please see the attachment.", True),
        ("Please use our new bank account from now on.", True),
        ("Hesabınızın şifresi değişti.", False),
        ("Hesap yöneticiniz değişti, yeni temsilciniz Ayşe Hanım.", False),
        ("IBAN bilgileriniz güncellendi.", False),
        ("IBAN'ımız değişmedi, aynı hesabı kullanabilirsiniz.", False),
        ("Banka hesabımız değişirse size telefonla haber veririz.", False),
        ("Your bank account details have been updated.", False),
    ],
)
def test_changed_account_without_a_number(body, flagged):
    # Also from the supplier's real address: that mailbox may have been taken over.
    auth = PASS.replace("firma.com.tr", "ozturklojistik.com.tr")
    result, plain = supplier("A <a@ozturklojistik.com.tr>", body, auth)
    assert ("payment_new_account" in [r["code"] for r in result["reasons"]]) == flagged
    assert "payment" not in plain["modules"]
    if flagged:
        assert result["category"] in ("Suspicious", "Phishing")


def test_administrator_settings_are_cleaned():
    good = {"companyDomains": ["@Firma.com.tr", "firma.com.tr"], "suppliers": "abc.com", "autoCheck": False}
    good |= {"panelUrl": "https://panel.firma.com.tr/x/", "panelKey": " k ", "other": 1}
    bad = {"companyDomains": ["gmail.com"], "panelUrl": "http://panel.firma.com.tr", "autoCheck": "yes"}
    first, second, empty = run(policies=[good, bad, {}])["policies"]
    assert first == {
        "companyDomains": ["firma.com.tr"], "suppliers": ["abc.com"], "autoCheck": False,
        "panelUrl": "https://panel.firma.com.tr/x", "panelKey": "k",
    }  # fmt: skip
    assert second["companyDomains"] == [] and second["panelUrl"] == "" and "autoCheck" not in second
    assert len(second["ignored"]) == 3
    assert empty == {}
