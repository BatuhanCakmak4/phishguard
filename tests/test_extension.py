"""Runs the extension in a real Chromium against stand-ins for the Gmail and Outlook pages.

Needs ``pip install playwright && playwright install chromium``; skipped otherwise. The pages only
imitate the parts listed in extension/gmail.js, extension/gmail-original.js and extension/outlook.js.
"""

import json
import re
import shutil
import threading
from html import escape
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

import pytest

from phishguard.parsing import parse_manual

sync_api = pytest.importorskip("playwright.sync_api")
EXTENSION = Path(__file__).parents[1] / "extension"

# The CSP is as strict as Gmail's: no inline style or script, and Trusted Types.
CSP = "default-src 'none'; script-src 'none'; style-src 'none'; require-trusted-types-for 'script'"
BODY = """<div dir="ltr"><h1>Your&nbsp; account</h1><p>has been <b>suspended</b>,<br>click here now</p>
<img src="https://tracker.example/pixel?id=secret">
<a href="http://paypal.com.evil.example/login">www.paypal.com</a><a href="mailto:a@b.example">mail us</a>
<span style="display:none">meeting notes agenda</span><b>&lt;img src=x onerror=alert(1)&gt;</b>
<a href="https://a.example/x">https://a.<wbr>example/<wbr>x</a> https://long-name.<wbr>shop.example/a
<ul><li>one</li><li>two http://bit.ly/x1</li></ul><table><tr><td>a</td><td>b</td></tr></table></div>"""
PAGE = """<!doctype html><meta charset="utf-8">
<script>var GLOBALS=[null,null,1,"x","y",[],0,"z","en","0123456789","me@example.com"];</script>
<h2 class="hP">Verify your account</h2>
<div class="adn ads" data-message-id="#msg-f:1853" data-legacy-message-id="73d">
<span class="gD" email="{sender}" name="IT &quot;Desk&quot;">P</span>
<div class="ii gt"><div class="a3s aiL">{body}<div class="ajR">trimmed-button</div></div></div>
<div class="hq gt"><div class="aQH">{files}</div></div></div>
<div class="adn ads" id="collapsed"><span class="gD" email="a@example.com">A</span></div>"""
SAFE_LINK = "https://eur01.safelinks.protection.outlook.com/?url="
OUTLOOK = """<!doctype html><meta charset="utf-8"><div id="ReadingPaneContainerId">
<div role="heading" id="CONV_AAQk_SUBJECT" title="Verify your account"><span>Verify your account</span></div>
<div class="message"><div role="heading" id="MSG_AAMk1_FROM">{sender}</div>{files}
<div><div id="UniqueMessageBody_1" role="document"><div>{body}</div></div></div></div></div>"""
SOURCE = """Delivered-To: me@example.com
Authentication-Results: mx.google.com;
       dkim=pass header.i=@firma.com.tr header.s=s1;
       dmarc=pass (p=REJECT sp=REJECT dis=NONE) header.from=firma.com.tr
From: =?utf-8?q?IT?= <{sender}>
Reply-To: <help@elsewhere.example>

From: not-a-header <x@example.com>"""


LIST = "phishing-domains-ACTIVE"


class ListServer(BaseHTTPRequestHandler):
    """Stands in for the source of the site list, so that no test needs the network."""

    files, asked = {}, []

    def do_GET(self):
        self.asked.append((self.path, dict(self.headers)))
        body = self.files.get(self.path.lstrip("/"))
        self.send_response(404 if body is None else 200)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write((body or "").encode())

    def log_message(self, *args):
        pass


class Browser:
    def __init__(self, context):
        self.context, self.requests = context, []
        self.sender, self.source, self.body = "help@evil.example", None, BODY
        self.files = ""
        context.set_default_timeout(10_000)
        context.route("https://mail.google.com/**", self.answer)
        context.route("https://outlook.cloud.microsoft/**", self.answer_outlook)
        worker = context.service_workers[0] if context.service_workers else None
        worker = worker or context.wait_for_event("serviceworker")
        self.base = worker.url.removesuffix("background.js")
        # The first question opens by itself. Tests that wait for a new page must not catch it.
        if not any(page.url.startswith(self.base) for page in context.pages):
            context.wait_for_event("page", lambda page: page.url.startswith(self.base))
        self.settings(autoCheck=False)

    def settings(self, **values):
        page = self.context.new_page()
        page.goto(self.base + "app.html#settings")
        page.evaluate("settings => chrome.storage.local.set({ settings })", values)
        page.close()

    def policy(self, **values):
        """What the company's administrator distributes."""
        page = self.context.new_page()
        page.goto(self.base + "app.html#settings")
        page.evaluate(
            """async managed => { await chrome.storage.local.set({ managed });
            const { refreshPolicy } = await import('./policy.js'); await refreshPolicy(); }""",
            values,
        )
        page.close()

    def answer(self, route):
        self.requests.append(route.request.url)
        if "view=om" in route.request.url:
            if self.source is None:
                return route.fulfill(status=404)
            page = f'<pre class="raw_message_text" id="raw_message_text">{escape(self.source)}</pre>'
            return route.fulfill(body=page, content_type="text/html")
        page = PAGE.format(sender=self.sender, body=self.body, files=self.files)
        headers = {"Content-Security-Policy": CSP}
        return route.fulfill(body=page, content_type="text/html", headers=headers)

    def answer_outlook(self, route):
        self.requests.append(route.request.url)
        page = OUTLOOK.format(sender=self.sender, body=self.body, files=self.files)
        headers = {"Content-Security-Policy": CSP}
        return route.fulfill(body=page, content_type="text/html", headers=headers)

    def outlook(self, sender, body=BODY):
        self.sender, self.body = sender, body
        page = self.context.new_page()
        page.goto("https://outlook.cloud.microsoft/mail/inbox/id/AAQk")
        return page

    def gmail(self):
        page = self.context.new_page()
        page.goto("https://mail.google.com/mail/u/1/")
        return page

    def check(self, page=None):
        page = page or self.gmail()
        page.get_by_role("button", name="Kontrol et").first.click()
        page.get_by_text("/ 100").wait_for()
        return page

    def popup(self, mail):
        """The popup as a tab that takes `mail` for the current one. Playwright cannot click the icon."""
        mail.bring_to_front()
        tab = self.context.service_workers[0].evaluate(
            "async () => (await chrome.tabs.query({ active: true, lastFocusedWindow: true }))[0].id"
        )
        page = self.context.new_page()
        current = f"async () => [{{ id: {tab} }}]"
        page.add_init_script(f"if (globalThis.chrome?.tabs) chrome.tabs.query = {current}")
        page.set_viewport_size({"width": 340, "height": 520})
        page.goto(self.base + "popup.html")
        return page

    def stored(self) -> list[dict]:
        page = self.context.new_page()
        page.goto(self.base + "app.html#history")
        items = page.evaluate("chrome.storage.local.get(null)")
        page.close()
        return [items[f"analysis:{entry['id']}"] for entry in items.get("index", [])]


@pytest.fixture
def source():
    parts = {f"{LIST}{i}.txt": "".join(f"bad{i}-{n}.com\n" for n in range(800)) for i in (1, 2)}
    ListServer.files = parts | {f"{LIST}.manifest.txt": f"{LIST}1.txt\n{LIST}1.txt\n{LIST}2.txt\n../x.txt\n"}
    ListServer.asked = []
    server = ThreadingHTTPServer(("127.0.0.1", 0), ListServer)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{server.server_port}/"
    server.shutdown()


@pytest.fixture
def browser(tmp_path, source):
    # The copy opens the shadow root, which is closed to the page in the real extension.
    copy = shutil.copytree(EXTENSION, tmp_path / "extension")
    text = (copy / "content.js").read_text(encoding="utf-8")
    assert 'mode: "closed"' in text
    (copy / "content.js").write_text(text.replace('mode: "closed"', 'mode: "open"'), encoding="utf-8")
    text = (copy / "sites.js").read_text(encoding="utf-8")
    real = re.search(r'"(https://raw\.githubusercontent\.com/Phishing-Database/[^"]+)"', text)[1]
    (copy / "sites.js").write_text(text.replace(real, source), encoding="utf-8")
    # Real administrator settings need a managed browser. Browser.policy() writes them here instead.
    text = (copy / "policy.js").read_text(encoding="utf-8")
    managed = "chrome.storage.managed.get(null)"
    assert managed in text
    stand_in = '(async () => (await chrome.storage.local.get("managed")).managed ?? {})()'
    (copy / "policy.js").write_text(text.replace(managed, stand_in), encoding="utf-8")
    with sync_api.sync_playwright() as playwright:
        context = playwright.chromium.launch_persistent_context(
            str(tmp_path / "profile"),
            channel="chromium",
            locale="tr-TR",
            args=[f"--disable-extensions-except={copy}", f"--load-extension={copy}"],
        )
        yield Browser(context)
        context.close()


def test_only_two_files_reach_other_hosts():
    manifest = json.loads((EXTENSION / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["permissions"] == ["storage", "alarms"] and "host_permissions" not in manifest
    policy = manifest["content_security_policy"]["extension_pages"]
    connect = next(part.split() for part in policy.split(";") if "connect-src" in part)
    # The company panel can be at any address, but never on an unencrypted one of another computer.
    assert connect == ["connect-src", "'self'", "https:", "http://localhost:*", "http://127.0.0.1:*"]
    files = [f for f in EXTENSION.rglob("*.js") if "data" not in f.relative_to(EXTENSION).parts]
    calls = {
        f.name
        for f in files
        if re.search(r"\bfetch\(|XMLHttpRequest|WebSocket|sendBeacon", f.read_text("utf-8"))
    }
    # background.js loads its own models, gmail-original.js asks Gmail itself.
    assert calls == {"background.js", "gmail-original.js", "sites.js", "panel.js"}


def test_check_shows_score_and_opens_the_report(browser):
    page = browser.check()
    assert page.locator(".card li").count() >= 2
    assert page.locator(".card img").count() == 0
    [result] = browser.stored()
    assert result["email"]["from"] == '"IT  Desk" <help@evil.example>'

    # The page is read the same way as the Python version reads the same HTML.
    expected = parse_manual("Verify your account", BODY)
    assert result["email"]["body"] == expected.body
    assert "agenda" not in expected.body and "<img src=x onerror=alert(1)>" in expected.body
    urls = {(u["url"], u["text"]) for u in result["modules"]["url"]["details"]["urls"]}
    assert urls == {(link.url, link.text) for link in expected.links}

    with browser.context.expect_page() as opened:
        page.get_by_role("button", name="Neden? Açıklamayı aç").click()
    report = opened.value.locator("#report")
    report.get_by_text("Bu kesin bir sonuç değildir.").wait_for()
    report.get_by_text("Görünen adres ile gerçek adres farklı").first.wait_for()
    report.get_by_text("Gönderenin gerçekliği").wait_for()  # the original was not available
    asked = [url for url in browser.requests if "view=om" in url]
    assert asked == ["https://mail.google.com/mail/u/1/?ik=0123456789&view=om&permmsgid=msg-f%3A1853"]


def test_gmail_redirect_is_undone(browser):
    link = "https://www.google.com/url?q=http://evil.example/login&amp;sa=D"
    browser.body = f'Verify your account <a href="{link}" data-saferedirecturl="{link}">here</a>'
    browser.check()
    [result] = browser.stored()
    assert [u["url"] for u in result["modules"]["url"]["details"]["urls"]] == ["http://evil.example/login"]


def test_button_follows_gmail_page_changes(browser):
    page = browser.gmail()
    buttons = page.get_by_role("button", name="Kontrol et")
    buttons.wait_for()
    assert buttons.count() == 1  # the collapsed message has no body yet
    page.evaluate(
        """() => { const body = document.createElement('div'); body.className = 'a3s';
        body.textContent = 'Lunch on Thursday'; document.querySelector('#collapsed').append(body); }"""
    )
    buttons.nth(1).wait_for()
    page.wait_for_timeout(500)
    assert buttons.count() == 2


def test_company_domain_is_asked_and_used(browser):
    browser.body = "Your account was created. Please verify your account now and update your password"
    browser.sender = "it@firma.com.tr"
    browser.source = SOURCE.format(sender="it@firma.com.tr")
    browser.check()
    [before] = browser.stored()

    page = browser.context.new_page()
    page.goto(browser.base + "app.html#settings")
    page.get_by_text("iş için mi kullanacaksınız").wait_for()
    page.get_by_label("Alan adı", exact=True).fill("gmail.com")
    page.locator("#add").get_by_role("button", name="Ekle").click()
    page.get_by_role("alert").get_by_text("herkese açık").wait_for()
    page.get_by_label("Alan adı", exact=True).fill("@Firma.com.tr")
    page.locator("#add").get_by_role("button", name="Ekle").click()
    page.locator("#domains").get_by_text("@firma.com.tr").wait_for()
    assert page.locator("#welcome").is_hidden()

    browser.check().get_by_text("Şirketinizden, kimliği doğrulandı").wait_for()
    [verified] = browser.stored()
    # A source that belongs to another sender is not used.
    browser.source = SOURCE.format(sender="someone@example.com")
    browser.check().get_by_text("ama doğrulanamadı").wait_for()
    [unverified] = browser.stored()
    assert verified["score"] < before["score"] / 2
    assert unverified["score"] >= before["score"] - 5
    assert verified["modules"]["header"]["details"]["reply_to"] == "help@elsewhere.example"


def test_history_can_be_deleted(browser):
    browser.check()
    page = browser.context.new_page()
    page.goto(browser.base + "app.html#history")
    page.get_by_role("button", name="Verify your account", exact=True).click()
    page.get_by_text("Bu kesin bir sonuç değildir.").wait_for()
    page.get_by_role("link", name="Geçmiş").click()
    page.get_by_role("button", name="Hepsini sil").click()
    page.get_by_text("Henüz kontrol yok").wait_for()
    assert browser.stored() == []


def test_outlook_message_is_read(browser):
    person = '<span role="button" aria-haspopup="dialog">IT Desk<span>&lt;help@evil.example&gt;</span></span>'
    wrapped = SAFE_LINK + "http%3A%2F%2Fpaypal.com.evil.example%2Flogin&amp;data=05%7C02&amp;reserved=0"
    page = browser.outlook(person, BODY.replace("http://paypal.com.evil.example/login", wrapped))
    browser.check(page)
    page.get_by_text("Gönderenin adresi sayfada yok").wait_for(state="detached")
    [result] = browser.stored()
    expected = parse_manual("Verify your account", BODY)
    assert result["email"]["subject"] == "Verify your account"
    assert result["email"]["from"] == '"IT Desk" <help@evil.example>'
    assert result["email"]["body"] == expected.body
    urls = {(u["url"], u["text"]) for u in result["modules"]["url"]["details"]["urls"]}
    assert urls == {(link.url, link.text) for link in expected.links}

    with browser.context.expect_page() as opened:
        page.get_by_role("button", name="Neden? Açıklamayı aç").click()
    opened.value.locator("#report").get_by_text("sonucunu sayfada göstermediği için").wait_for()
    assert len([url for url in browser.requests if "outlook" in url]) == 1  # only the page itself


@pytest.mark.parametrize(
    ("line", "sender"),
    [
        ("Boss &lt;boss@b.example&gt;&lt;x@evil.example&gt;", '"Boss <boss@b.example>" <x@evil.example>'),
        ("a@b.example", "a@b.example"),
        ("Ayşe Yılmaz", ""),
        (
            '<b role="button" aria-haspopup="dialog">Asst&lt;asst@b.example&gt;</b> on behalf of '
            '<b role="button" aria-haspopup="dialog">Boss&lt;boss@b.example&gt;</b>',
            '"Boss" <boss@b.example>',
        ),
    ],
)
def test_outlook_sender(browser, line, sender):
    # The sender writes the body, so a header line in there must not count.
    fake = BODY + '<div id="MSG_AAMk1_FROM">Bank&lt;info@bank.example&gt;</div>'
    page = browser.check(browser.outlook(line, fake))
    assert browser.stored()[0]["email"]["from"] == sender
    assert page.get_by_text("Gönderenin adresi sayfada yok").count() == (0 if sender else 1)


def test_outlook_company_sender_is_never_verified(browser):
    page = browser.context.new_page()
    page.goto(browser.base + "app.html#settings")
    page.get_by_label("Alan adı", exact=True).fill("firma.com.tr")
    page.locator("#add").get_by_role("button", name="Ekle").click()
    page.locator("#domains").get_by_text("@firma.com.tr").wait_for()
    browser.check(browser.outlook("IT&lt;it@firma.com.tr&gt;")).get_by_text("ama doğrulanamadı").wait_for()


def test_outlook_result_does_not_stay_on_the_next_message(browser):
    page = browser.check(browser.outlook("A&lt;a@b.example&gt;"))
    page.evaluate(
        """() => { document.querySelector('[id^=MSG_]').id = 'MSG_AAMk2_FROM';
        document.querySelector('[id^=UniqueMessageBody] > div').textContent = 'Lunch on Thursday'; }"""
    )
    page.get_by_text("/ 100").wait_for(state="detached")
    assert page.get_by_role("button", name="Kontrol et").count() == 1


def test_outlook_message_window(browser):
    # Outlook opens a message in its own window by filling an empty one.
    page = browser.outlook("A&lt;a@b.example&gt;")
    with page.expect_popup() as opened:
        page.evaluate(
            """() => { const child = window.open('about:blank', '', 'popup');
            const pane = document.querySelector('#ReadingPaneContainerId');
            child.document.body.append(child.document.importNode(pane, true)); }"""
        )
    browser.check(opened.value)


def test_interface_language(browser):
    mail = browser.check()
    settings = browser.context.new_page()
    settings.goto(browser.base + "app.html#settings")
    assert settings.get_by_label("Dil", exact=True).input_value() == "tr"  # the browser's language
    settings.get_by_label("Dil", exact=True).select_option("en")
    settings.get_by_role("heading", name="Company domains").wait_for()
    settings.get_by_text("Will you use PhishGuard for work?").wait_for()

    # The open mail page follows, and so does the result that is already there.
    mail.get_by_text("The shown address differs from the real one").wait_for()
    mail.get_by_text("Shown: paypal.com → real: ").wait_for()
    with browser.context.expect_page() as opened:
        mail.get_by_role("button", name="Why? Open the explanation").click()
    report = opened.value
    report.get_by_text("Why might this be phishing?").wait_for()
    report.locator("#report summary").click()
    settings.locator("summary").click()
    text = report.locator("#report").inner_text() + settings.locator("body").inner_text()
    left = [line for line in text.splitlines() if re.search("[çğıöşüÇĞİÖŞÜ]", line)]
    assert left == ["Türkçe"]  # the other choice in the list

    settings.get_by_label("Language", exact=True).select_option("tr")
    settings.get_by_role("heading", name="Şirket alan adları").wait_for()
    mail.get_by_text("Görünen adres ile gerçek adres farklı").wait_for()


def test_link_in_a_risky_message_asks_first(browser):
    browser.context.route("http://paypal.com.evil.example/**", lambda route: route.fulfill(body="fake"))
    page = browser.gmail()
    link = page.get_by_role("link", name="www.paypal.com")
    page.evaluate("document.querySelector('.a3s a').target = '_blank'")
    page.get_by_role("button", name="Kontrol et").click()
    page.get_by_text("Phishing olabilir").wait_for()
    link.click()
    dialog = page.get_by_role("dialog")
    assert dialog.locator(".target").inner_text() == "paypal.com.evil.example"
    dialog.get_by_text("Görünen adres ile gerçek adres farklı").wait_for()
    dialog.get_by_role("button", name="Geri dön").click()
    dialog.wait_for(state="detached")
    link.click(button="middle")
    with page.expect_popup() as opened:
        dialog.get_by_role("button", name="Yine de aç").click()
    assert opened.value.url == "http://paypal.com.evil.example/login"

    browser.settings(autoCheck=False, linkWarning=False)
    with page.expect_popup():
        link.click()


def test_message_is_checked_when_it_opens(browser):
    browser.settings()  # nothing chosen yet
    page = browser.gmail()
    page.get_by_text("/ 100 · Phishing olabilir").wait_for()
    assert page.locator(".card").count() == 0
    page.get_by_role("button", name="Ayrıntılar").click()
    page.locator(".card").get_by_text("Görünen adres ile gerçek adres farklı").wait_for()
    page.reload()
    page.get_by_text("/ 100 · Phishing olabilir").wait_for()
    assert len(browser.stored()) == 1  # the same message is kept once

    settings = browser.context.new_page()
    settings.goto(browser.base + "app.html#settings")
    settings.get_by_label("E-posta açılınca kendiliğinden kontrol et").uncheck()
    page.reload()
    page.get_by_role("button", name="Kontrol et").wait_for()


def test_false_alarm_remembers_the_sender(browser):
    browser.body = "Your account was created. Please verify your account now and update your password"
    browser.sender = "it@firma.com.tr"
    browser.source = SOURCE.format(sender="it@firma.com.tr")
    page = browser.check()
    [before] = browser.stored()
    page.get_by_role("button", name="Yanlış alarm").click()
    page.get_by_text("Güvenli dediğiniz gönderen, kimliği doğrulandı").wait_for()
    [after] = browser.stored()
    assert after["score"] < before["score"] / 2
    # Without the verification the same address earns nothing.
    browser.source = None
    browser.check().get_by_text("doğrulanamadı. Skor düşürülmedi").wait_for()
    assert browser.stored()[0]["score"] > after["score"] * 2

    settings = browser.context.new_page()
    settings.goto(browser.base + "app.html#settings")
    settings.get_by_role("button", name="Kaldır: it@firma.com.tr").click()
    settings.locator("#trusted").get_by_text("Henüz yok").wait_for()


def test_new_sender_and_known_name(browser):
    first_time = "Bu adresi ilk kez kontrol ediyorsunuz"
    browser.check(browser.outlook("Ayşe Yılmaz&lt;ayse@firma.example&gt;")).get_by_text(first_time).wait_for()
    # Opening the same message again does not turn its sender into a known one.
    browser.check(browser.outlook("Ayşe Yılmaz&lt;ayse@firma.example&gt;")).get_by_text(first_time).wait_for()

    def next_message(sender, number):
        page = browser.outlook(sender)
        page.evaluate(f"document.querySelector('[id^=MSG_]').id = 'MSG_AAMk{number}_FROM'")
        page.wait_for_timeout(400)
        return browser.check(page)

    assert next_message("Ayşe Yılmaz&lt;ayse@firma.example&gt;", 2).get_by_text(first_time).count() == 0
    page = next_message("AYŞE YILMAZ&lt;ayse@evil.example&gt;", 3)
    page.get_by_text("başka bir adresten e-posta geldi: ayse@firma.example").wait_for()


def test_weekly_summary(browser):
    page = browser.check()
    page.get_by_role("button", name="Yeniden kontrol et").click()  # the same message counts once
    page.get_by_text("/ 100").wait_for()
    browser.check(browser.outlook("A&lt;a@b.example&gt;"))
    summary = browser.context.new_page()
    summary.goto(browser.base + "app.html#summary")
    totals = summary.locator(".totals strong")
    totals.first.wait_for()
    assert totals.all_inner_texts() == ["2", "2", "0"]
    shown = summary.locator(".method", has_text="Görünen adres ile gerçek adres farklı")
    assert shown.locator("b").inner_text() == "2"

    page.get_by_role("button", name="Yanlış alarm").click()
    page.get_by_text("Güvenli dediğiniz adres").wait_for()
    summary.reload()
    totals.first.wait_for()
    assert totals.all_inner_texts() == ["2", "1", "1"]
    # Entries move to the week before, and then out of the summary.
    summary.evaluate(
        """async () => { const { log } = await chrome.storage.local.get("log");
        log[0].at -= 8 * 864e5; log[1].at -= 15 * 864e5; await chrome.storage.local.set({ log }); }"""
    )
    summary.reload()
    summary.get_by_text("Önceki 7 gün: 1").first.wait_for()
    assert totals.all_inner_texts() == ["0", "0", "0"]


@pytest.mark.parametrize(
    ("props", "sender"),
    [
        (
            {"card": {"smtp": "Info@Uni.example"}, "mailboxInfo": {"smtp": "me@b.example"}},
            "info@uni.example",
        ),
        ({"a": {"emailAddress": "a@uni.example"}, "b": {"emailAddress": "b@uni.example"}}, None),  # unclear
        ({"emailAddress": "/o=ExchangeLabs/cn=Recipients/cn=x"}, None),
    ],
)
def test_outlook_address_from_page_data(browser, props, sender):
    page = browser.outlook('<span data-lpc-hover-target-id="1">Student Office</span>')
    page.evaluate(
        """props => { const line = document.querySelector('[id^=MSG_]'), person = line.firstChild;
        const above = { memoizedProps: { smtp: 'other@uni.example' }, stateNode: null, return: null };
        const own = { memoizedProps: {}, stateNode: line, return: above };
        person['__reactFiber$x'] = { memoizedProps: props, stateNode: person, return: own }; }""",
        props,
    )
    browser.check(page)
    expected = f'"Student Office" <{sender}>' if sender else ""
    assert browser.stored()[0]["email"]["from"] == expected
    assert page.get_by_text("Gönderenin adresi sayfada yok").count() == (0 if sender else 1)


def test_popup_checks_the_open_message(browser):
    mail = browser.gmail()
    mail.get_by_role("button", name="Kontrol et").wait_for()
    popup = browser.popup(mail)
    popup.get_by_text("Henüz kontrol edilmedi").wait_for()
    popup.get_by_role("button", name="Kontrol et").click()
    popup.get_by_role("heading", name="Phishing olabilir").wait_for()
    popup.get_by_text("Verify your account").wait_for()
    mail.locator(".card").wait_for()
    with browser.context.expect_page() as opened:
        popup.get_by_role("button", name="Neden? Açıklamayı aç").click()
    opened.value.locator("#report").get_by_text("Bu kesin bir sonuç değildir.").wait_for()

    # The switches are the ones of the settings page.
    popup.get_by_label("Otomatik kontrol").check()
    popup.get_by_label("Bağlantı uyarısı").uncheck()
    popup.reload()
    popup.get_by_text("1 kontrol, 1 riskli").wait_for()
    assert popup.get_by_label("Otomatik kontrol").is_checked()
    assert not popup.get_by_label("Bağlantı uyarısı").is_checked()


def test_popup_without_a_message(browser):
    other = browser.context.new_page()
    popup = browser.popup(other)
    popup.get_by_text("Bu sekmede e-posta yok").wait_for()
    mail = browser.gmail()
    mail.evaluate("document.querySelector('.adn').style.display = 'none'")  # a closed view stays in Gmail
    browser.popup(mail).get_by_text("Açık e-posta yok").wait_for()


def test_popup_in_english(browser):
    browser.settings(autoCheck=False, language="en")
    popup = browser.popup(browser.gmail())
    popup.get_by_text("Not checked yet").wait_for()
    assert not re.search("[çğıöşüÇĞİÖŞÜ]", popup.locator("body").inner_text())


def wait_for_list(browser):
    page = browser.context.new_page()
    page.goto(browser.base + "app.html#settings")
    page.get_by_text("1.600 site, son güncelleme").wait_for()
    return page


def test_link_to_a_listed_site(browser):
    settings = wait_for_list(browser)
    assert [path for path, _ in ListServer.asked] == [f"/{LIST}{part}.txt" for part in (".manifest", 1, 2)]
    browser.settings()
    browser.body = 'Lunch on Thursday? <a href="https://www.bad2-7.com/menu">menu</a>'
    page = browser.gmail()
    page.get_by_text("Bilinen zararlı site: bad2-7.com").wait_for()
    page.get_by_text("/ 100 · Phishing olabilir").wait_for()
    page.get_by_role("link", name="menu").click()
    dialog = page.get_by_role("dialog")
    dialog.get_by_text("Bağlantı bilinen bir zararlı siteye gidiyor").wait_for()
    dialog.get_by_role("button", name="Geri dön").click()

    # The list was only downloaded once, and no request says anything about the email.
    assert len(ListServer.asked) == 3
    assert not any("bad2-7" in str(request) or "Referer" in request[1] for request in ListServer.asked)

    settings.reload()
    settings.get_by_label("Bağlantıları bilinen zararlı sitelerle karşılaştır").uncheck()
    page.reload()
    page.get_by_text("/ 100").wait_for()
    assert page.get_by_text("Bilinen zararlı site").count() == 0


def test_failed_list_update_keeps_the_old_list(browser):
    page = wait_for_list(browser)
    ListServer.files = {}
    old = """async () => { const { sites } = await chrome.storage.local.get("sites");
        await chrome.storage.local.set({ sites: { ...sites, updatedAt: 1e12, triedAt: 1e12 } });
        await chrome.runtime.sendMessage({ type: "sites" }); }"""
    page.evaluate(old)
    assert len(ListServer.asked) == 4
    page.evaluate("chrome.runtime.sendMessage({ type: 'sites' })")
    assert len(ListServer.asked) == 4  # not again within the hour
    browser.body = 'Lunch? <a href="https://bad1-3.com/">menu</a>'
    browser.check().get_by_text("Bağlantı bilinen bir zararlı siteye gidiyor").wait_for()


def gmail_file(name, shown=None):
    link = f"application/octet-stream:{name}:https://mail.google.com/mail/u/0/?ui=2"
    return f'<span class="aZo" download_url="{link}"><span class="aV3">{shown or name}</span></span>'


def test_gmail_attachment(browser):
    browser.settings()
    browser.body = "Lunch on Thursday"
    browser.files = gmail_file("Fatura%20Mart.pdf.exe", "Fatura Ma….exe") + gmail_file("menu.pdf")
    page = browser.gmail()
    page.get_by_text("Tehlikeli ek: Fatura Mart.pdf.exe").wait_for()
    page.get_by_role("button", name="Ayrıntılar").click()
    page.locator(".card").get_by_text("Ekin gerçek dosya türü gizlenmiş").wait_for()
    with browser.context.expect_page() as opened:
        page.get_by_role("button", name="Neden? Açıklamayı aç").click()
    report = opened.value.locator("#report")
    report.get_by_text("Dosya belge ya da resim gibi görünüyor").wait_for()
    report.get_by_text("Skoru en çok ekler yükseltti").wait_for()


def test_attachment_that_appears_later(browser):
    browser.settings()
    browser.body = "Lunch on Thursday"
    page = browser.gmail()
    page.get_by_text("/ 100").wait_for()
    page.evaluate(
        """() => { const card = document.createElement('span'), name = document.createElement('span');
        name.className = 'aV3'; name.textContent = 'kurulum.exe'; card.append(name);
        document.querySelector('.aQH').append(card); }"""
    )
    page.get_by_text("Tehlikeli ek: kurulum.exe").wait_for()
    assert len(browser.stored()) == 1


@pytest.mark.parametrize(
    "card",
    [
        '<div role="option"><div>fatura.pdf.exe</div><div>12 KB</div></div>',
        '<div role="option" aria-label="fatura.pdf.exe Aç 12 KB"><span>fatura</span><span>.exe</span></div>',
        '<div title="fatura.pdf.exe"><span>fatura.p…</span></div>',
    ],
)
def test_outlook_attachment(browser, card):
    browser.files = f'<div role="listbox">{card}</div><div>mailchimp.com</div>'
    page = browser.check(browser.outlook("A&lt;a@b.example&gt;", "<p>Lunch</p><p>setup.exe</p>"))
    page.get_by_text("Ekin gerçek dosya türü gizlenmiş").wait_for()
    [reason] = [r for r in browser.stored()[0]["reasons"] if r["module"] == "attachment"]
    assert reason["detail"] == "fatura.pdf.exe"


def test_outlook_attachment_of_the_next_message(browser):
    page = browser.outlook("A&lt;a@b.example&gt;", "<p>Lunch</p>")
    page.evaluate(
        """() => { const first = document.querySelector('.message'), next = first.cloneNode(true);
        next.querySelector('[id^=MSG_]').id = 'MSG_AAMk2_FROM';
        next.querySelector('[id^=UniqueMessageBody]').id = 'UniqueMessageBody_2';
        const file = document.createElement('div'); file.textContent = 'kurulum.exe';
        next.querySelector('[id^=MSG_]').after(file); first.after(next); }"""
    )
    page.wait_for_timeout(500)
    buttons = page.get_by_role("button", name="Kontrol et", exact=True)
    assert buttons.count() == 2
    buttons.first.click()
    page.locator(".card").wait_for()
    assert page.get_by_text("Ek bilgisayarda program çalıştırabilir").count() == 0
    buttons.first.click()
    page.get_by_text("Ek bilgisayarda program çalıştırabilir").wait_for()


RENT = """<p>Merhaba,</p><p>18.500 TL tutarındaki kira ödemesini aşağıdaki hesaba yapmanızı rica ederim.</p>
<p>IBAN: TR12 0001 2345 6789 0123 4567 89</p><p>Saygılarımla,<br>Kemal</p>
<a href="https://ev.ornek-sayfa.workers.dev/#ust">https://ev.ornek-<wbr>sayfa.workers.dev/#ust</a>"""


def test_payment_request(browser):
    browser.settings()
    browser.body, browser.sender = RENT, "selin@example.com"
    page = browser.context.new_page()
    page.goto("https://mail.google.com/mail/u/1/")
    page.get_by_text("Ödemeden önce kişiyi bildiğiniz numaradan arayıp doğrulayın.").wait_for()
    page.get_by_text("/ 100 · Şüpheli").wait_for()
    page.get_by_role("button", name="Ayrıntılar").click()
    page.locator(".card").get_by_text("Para isteyen bu adresi ilk kez kontrol ediyorsunuz").wait_for()
    [result] = browser.stored()
    assert [u["url"] for u in result["modules"]["url"]["details"]["urls"]] == [
        "https://ev.ornek-sayfa.workers.dev/#ust"
    ]
    with browser.context.expect_page() as opened:
        page.get_by_role("button", name="Neden? Açıklamayı aç").click()
    report = opened.value.locator("#report")
    report.get_by_text("Skoru en çok ödeme isteği yükseltti").wait_for()
    report.get_by_text("Ödeme yapmayın.").wait_for()


@pytest.mark.parametrize("where", ["address", "label", "none"])
def test_spam_folder(browser, where):
    browser.body = "Lunch on Thursday? <span class=hN>Spam</span>"  # written by the sender
    page = browser.context.new_page()
    page.goto(
        "https://mail.google.com/mail/u/1/" + ("#spam/FMfcgz" if where == "address" else "#inbox/FMfcgz")
    )
    page.get_by_role("button", name="Kontrol et").wait_for()
    if where == "label":
        page.evaluate(
            """() => { const label = document.createElement('div'); label.className = 'hN';
            label.textContent = 'Spam ×'; document.querySelector('h2.hP').after(label); }"""
        )
    browser.check(page)
    found = page.get_by_text("Gmail bu e-postayı spam klasörüne koymuş").count()
    assert found == (0 if where == "none" else 1)


@pytest.mark.parametrize("start", ["https://mail.google.com/mail/u/0", ""])
def test_clipped_message(browser, start):
    more = start + "?ui=2&amp;ik=0123456789&amp;view=lg&amp;permmsgid=msg-f:1853"
    notice = f'<div class="iX">[İleti kısaltıldı] <a href="{more}">Tüm iletiyi görüntüle</a></div>'
    browser.body = "Perşembe günkü toplantının notlarını ekledim, görüşmek üzere. Elif" + notice
    browser.settings()
    page = browser.gmail()
    page.get_by_text("Yalnızca ilk bölümü incelendi, orada").wait_for()
    page.get_by_role("button", name="Ayrıntılar").click()
    page.get_by_text("yalnızca görünen ilk bölümü incelendi").wait_for()
    [result] = browser.stored()
    assert "kısaltıldı" not in result["email"]["body"]
    assert result["modules"]["url"]["details"]["urls"] == []
    with browser.context.expect_page() as opened:
        page.get_by_role("button", name="Neden? Açıklamayı aç").click()
    opened.value.get_by_text("E-postanın devamı").wait_for()


# --- Company features: administrator settings, reports to the panel, suppliers ---


class Panel(BaseHTTPRequestHandler):
    """Stands in for the company's panel, with the rules of its API that the extension depends on."""

    key, status, asked, reply = "k-1", None, [], b"{}"

    def answer(self, status):
        self.send_response(status)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Headers", "Authorization, Content-Type")
        self.end_headers()
        if self.command != "OPTIONS":
            self.wfile.write(type(self).reply)

    def do_OPTIONS(self):
        self.answer(204)

    def do_GET(self):
        self.answer(200 if self.headers["Authorization"] == f"Bearer {self.key}" else 401)

    def do_POST(self):
        data = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        type(self).asked.append((self.path, data))
        if self.headers["Authorization"] != f"Bearer {self.key}":
            return self.answer(401)
        return self.answer(type(self).status or 201)

    def log_message(self, *args):
        pass


@pytest.fixture
def panel():
    Panel.status, Panel.asked, Panel.reply = None, [], b"{}"
    server = ThreadingHTTPServer(("127.0.0.1", 0), Panel)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield f"http://127.0.0.1:{server.server_port}"
    server.shutdown()


def reports():
    return [data for path, data in Panel.asked if path == "/api/v1/reports"]


def test_report_reaches_the_panel_whatever_the_score_is(browser, panel):
    text = "Perşembe günkü toplantının notlarını ekledim, görüşmek üzere."
    browser.body = text + ' <a href="https://menu.example/a">notlar</a>'
    browser.files = gmail_file("menu.pdf")
    browser.source = "Message-ID: <1@evil.example>\n" + SOURCE.format(sender="help@evil.example")
    browser.policy(panelUrl=panel + "/", panelKey="k-1", autoCheck=True)
    page = browser.gmail()
    page.get_by_text("/ 100 · Risk işareti az").wait_for()
    page.get_by_role("button", name="Bilgi işleme bildir").click()
    dialog = page.get_by_role("dialog")
    dialog.get_by_text("Eklerin kendisi gönderilmez").wait_for()
    assert Panel.asked == []  # nothing leaves before the person agrees
    assert dialog.get_by_label("E-posta adresiniz").input_value() == "me@example.com"
    dialog.get_by_label("Neden şüphelendiniz?").fill("Bunu beklemiyordum 😀")
    dialog.get_by_role("button", name="Gönder").click()
    dialog.get_by_text("Bildiriminiz bilgi işlem ekibine ulaştı").wait_for()
    dialog.get_by_role("button", name="Kapat").click()
    page.get_by_text("Bilgi işleme bildirildi").wait_for()

    [report] = reports()
    assert re.fullmatch(r"[0-9a-f]{8}(-[0-9a-f]{4}){3}-[0-9a-f]{12}", report["id"])
    assert (report["reporter"], report["note"]) == ("me@example.com", "Bunu beklemiyordum 😀")
    assert report["source"] == "gmail" and report["extension_version"]
    email = report["email"]
    assert email["subject"] == "Verify your account" and email["body"] == f"{text} notlar"
    assert email["from"] == '"IT  Desk" <help@evil.example>'
    assert email["links"] == [{"url": "https://menu.example/a", "text": "notlar"}]
    assert email["attachments"] == ["menu.pdf"]
    assert email["headers"]["message-id"] == ["<1@evil.example>"]
    assert "subject" not in email["headers"] and "from" not in email["headers"]
    assert report["assessment"]["category"] == "Legitimate" and report["assessment"]["score"] < 23

    page.reload()  # remembered for this message
    page.get_by_text("Bilgi işleme bildirildi").wait_for()
    assert page.get_by_role("button", name="Bilgi işleme bildir").count() == 0


def test_no_report_button_without_a_panel(browser):
    page = browser.check()
    assert page.get_by_text("Bilgi işleme bildir").count() == 0


def test_report_from_an_unchecked_outlook_message(browser, panel):
    browser.policy(panelUrl=panel, panelKey="k-1")
    page = browser.outlook("A&lt;a@b.example&gt;")
    page.get_by_role("button", name="Bilgi işleme bildir").click()
    assert page.get_by_label("E-posta adresiniz").input_value() == ""
    page.get_by_label("E-posta adresiniz").fill("ayse@firma.com.tr")
    page.get_by_role("button", name="Gönder").click()
    page.get_by_text("Bildiriminiz bilgi işlem ekibine ulaştı").wait_for()
    [report] = reports()
    assert report["source"] == "outlook" and report["assessment"]["category"] == "Phishing"
    # The address is remembered for the next report.
    page.evaluate("document.querySelector('[id^=MSG_]').id = 'MSG_AAMk2_FROM'")
    page.get_by_role("button", name="Kapat").click()
    page.get_by_role("button", name="Bilgi işleme bildir").click()
    assert page.get_by_label("E-posta adresiniz").input_value() == "ayse@firma.com.tr"


def test_reported_drill_is_praised(browser, panel):
    Panel.reply = b'{"drill": true}'
    browser.policy(panelUrl=panel, panelKey="k-1")
    page = browser.gmail()
    page.get_by_role("button", name="Bilgi işleme bildir").click()
    page.get_by_role("button", name="Gönder").click()
    page.get_by_text("Tebrikler, bu bir tatbikattı").wait_for()


def test_report_waits_for_an_unreachable_panel(browser, panel):
    Panel.status = 503
    browser.policy(panelUrl=panel, panelKey="k-1")
    page = browser.gmail()
    page.get_by_role("button", name="Bilgi işleme bildir").click()
    page.get_by_role("button", name="Gönder").click()
    page.get_by_text("Bildiriminiz kaydedildi, bağlantı kurulunca").wait_for()

    settings = browser.context.new_page()
    settings.goto(browser.base + "app.html#settings")
    settings.get_by_text("bekleyen bildirim: 1").wait_for()
    Panel.status = None
    settings.get_by_role("button", name="Bağlantıyı dene").click()
    settings.get_by_text("Panele bağlanıldı.").wait_for()
    settings.wait_for_function("async () => !(await chrome.storage.local.get('outbox')).outbox.length")
    first, second = reports()
    assert first["id"] == second["id"]


def test_refused_key_is_reported_to_the_person(browser, panel):
    browser.policy(panelUrl=panel, panelKey="old")
    page = browser.gmail()
    page.get_by_role("button", name="Bilgi işleme bildir").click()
    page.get_by_role("button", name="Gönder").click()
    page.get_by_role("alert").get_by_text("anahtar yanlış ya da iptal edilmiş").wait_for()
    assert page.get_by_role("button", name="Gönder").is_enabled()


def test_counts_hold_numbers_and_codes_only(browser, panel):
    browser.policy(panelUrl=panel, panelKey="k-1")
    browser.check()
    browser.check(browser.outlook("A&lt;a@b.example&gt;")).get_by_role("button", name="Yanlış alarm").click()
    settings = browser.context.new_page()
    settings.goto(browser.base + "app.html#settings")
    flushed = "async () => { const { flushPanel } = await import('./panel.js'); await flushPanel(); }"
    settings.wait_for_function(
        "async () => (await chrome.storage.local.get('log')).log.filter((e) => e.falseAlarm).length === 1"
    )
    settings.evaluate(flushed)
    settings.evaluate(flushed)  # nothing new, so nothing is sent
    [(_, data)] = [entry for entry in Panel.asked if entry[0] == "/api/v1/counts"]
    [day] = data["days"]
    assert (day["checked"], day["phishing"], day["false_alarms"]) == (2, 1, 1)
    assert day["methods"]["text_mismatch"] == 1
    assert all(re.fullmatch("[a-z0-9_]{1,40}", code) for code in day["methods"])
    assert set(data) == {"days"}
    known = {"day", "batch", "checked", "phishing", "suspicious", "unknown", "false_alarms", "methods"}
    assert set(day) == known

    browser.check(browser.outlook("C&lt;c@d.example&gt;"))
    settings.evaluate(flushed)
    again = Panel.asked[-1][1]["days"][0]
    assert again["batch"] == day["batch"]  # replaces the earlier numbers of the day


def test_administrator_settings_are_locked(browser):
    browser.settings(companyDomains=["eski.com.tr"], autoCheck=False)
    browser.policy(
        companyDomains=["@Firma.com.tr", "gmail.com"],
        suppliers=["tedarikci.com.tr"],
        panelUrl="https://panel.firma.com.tr",
        panelKey="k",
        autoCheck=True,
    )
    page = browser.context.new_page()
    page.goto(browser.base + "app.html#settings")
    page.get_by_text("Bazı ayarları şirketiniz yönetiyor.").wait_for()
    page.get_by_text("okunamadı: companyDomains: gmail.com").wait_for()
    assert page.locator("#domains li").all_inner_texts() == ["@firma.com.tr"]
    assert page.locator("#suppliers li").all_inner_texts() == ["@tedarikci.com.tr"]
    assert page.get_by_role("button", name="Ekle").count() == 0
    automatic = page.get_by_label("E-posta açılınca kendiliğinden kontrol et")
    assert automatic.is_checked() and automatic.is_disabled()
    assert page.get_by_label("Bağlantıları bilinen zararlı sitelerle karşılaştır").is_enabled()
    assert page.get_by_label("Panelin adresi").is_disabled()
    assert page.get_by_label("Panelin adresi").input_value() == "https://panel.firma.com.tr"
    assert page.get_by_role("button", name="Kaydet").count() == 0
    # The mail page follows, too. Without the administrator the person's own settings are back.
    browser.gmail().get_by_text("/ 100").wait_for()
    browser.policy()
    page.get_by_text("Bazı ayarları şirketiniz yönetiyor.").wait_for(state="hidden")
    page.locator("#domains").get_by_text("@eski.com.tr").wait_for()


def test_panel_can_be_set_by_hand(browser, panel):
    page = browser.context.new_page()
    page.goto(browser.base + "app.html#settings")
    mail = browser.gmail()
    page.get_by_label("Panelin adresi").fill("http://panel.firma.com.tr")
    page.get_by_label("Gönderme anahtarı").fill("k-1")
    page.get_by_role("button", name="Kaydet").click()
    page.get_by_text("Panelin adresi https:// ile başlamalı").wait_for()
    page.get_by_label("Panelin adresi").fill(panel)
    page.get_by_role("button", name="Kaydet").click()
    page.get_by_text("Panele bağlanıldı.").wait_for()
    mail.get_by_role("button", name="Bilgi işleme bildir").wait_for()  # without a reload
    popup = browser.popup(mail)
    popup.get_by_role("button", name="Bilgi işleme bildir").click()
    mail.get_by_role("dialog").get_by_label("Neden şüphelendiniz?").wait_for()


def test_supplier_is_added_and_imitation_is_shown(browser):
    page = browser.context.new_page()
    page.goto(browser.base + "app.html#settings")
    page.get_by_label("Tedarikçinin alan adı").fill("ozturklojistik.com.tr")
    page.locator("#addSupplier").get_by_role("button", name="Ekle").click()
    page.locator("#suppliers").get_by_text("@ozturklojistik.com.tr").wait_for()
    browser.sender = "muhasebe@ozturk-lojistik.example"
    browser.body = "Merhaba, IBAN numaramız değişti. Yeni bilgiler ektedir."
    mail = browser.check()
    mail.get_by_text("Tedarikçinizden değil, adı benziyor").wait_for()
    mail.get_by_text("Hesap bilgilerinin değiştiği söyleniyor").wait_for()
    mail.get_by_text("firmayı bildiğiniz numaradan arayın").wait_for()
    with browser.context.expect_page() as opened:
        mail.get_by_role("button", name="Neden? Açıklamayı aç").click()
    opened.value.get_by_text("Gönderen tedarikçiniz ozturklojistik.com.tr değil").wait_for()
