"""Runs the Gmail extension in a real Chromium against a stand-in Gmail page.

Needs ``pip install playwright && playwright install chromium``; skipped otherwise. The page only
imitates the parts of Gmail listed in extension/extract.js and extension/original.js.
"""

import json
import shutil
from html import escape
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
<ul><li>one</li><li>two http://bit.ly/x1</li></ul><table><tr><td>a</td><td>b</td></tr></table></div>"""
PAGE = """<!doctype html><meta charset="utf-8">
<script>var GLOBALS=[null,null,1,"x","y",[],0,"z","en","0123456789","me@example.com"];</script>
<h2 class="hP">Verify your account</h2>
<div class="adn ads" data-message-id="#msg-f:1853" data-legacy-message-id="73d">
<span class="gD" email="{sender}" name="IT &quot;Desk&quot;">P</span>
<div class="ii gt"><div class="a3s aiL">{body}<div class="ajR">trimmed-button</div></div></div></div>
<div class="adn ads" id="collapsed"><span class="gD" email="a@example.com">A</span></div>"""
SOURCE = """Delivered-To: me@example.com
Authentication-Results: mx.google.com;
       dkim=pass header.i=@firma.com.tr header.s=s1;
       dmarc=pass (p=REJECT sp=REJECT dis=NONE) header.from=firma.com.tr
From: =?utf-8?q?IT?= <{sender}>
Reply-To: <help@elsewhere.example>

From: not-a-header <x@example.com>"""


class Browser:
    def __init__(self, context):
        self.context, self.requests = context, []
        self.sender, self.source, self.body = "help@evil.example", None, BODY
        context.set_default_timeout(10_000)
        context.route("https://mail.google.com/**", self.answer)
        worker = context.service_workers[0] if context.service_workers else None
        worker = worker or context.wait_for_event("serviceworker")
        self.base = worker.url.removesuffix("background.js")

    def answer(self, route):
        self.requests.append(route.request.url)
        if "view=om" in route.request.url:
            if self.source is None:
                return route.fulfill(status=404)
            page = f'<pre class="raw_message_text" id="raw_message_text">{escape(self.source)}</pre>'
            return route.fulfill(body=page, content_type="text/html")
        page = PAGE.format(sender=self.sender, body=self.body)
        headers = {"Content-Security-Policy": CSP}
        return route.fulfill(body=page, content_type="text/html", headers=headers)

    def gmail(self):
        page = self.context.new_page()
        page.goto("https://mail.google.com/mail/u/1/")
        return page

    def check(self):
        page = self.gmail()
        page.get_by_role("button", name="Kontrol et").first.click()
        page.get_by_text("/ 100").wait_for()
        return page

    def stored(self) -> list[dict]:
        page = self.context.new_page()
        page.goto(self.base + "app.html#history")
        items = page.evaluate("chrome.storage.local.get(null)")
        page.close()
        return [items[f"analysis:{entry['id']}"] for entry in items.get("index", [])]


@pytest.fixture
def browser(tmp_path):
    # The copy opens the shadow root, which is closed to the page in the real extension.
    copy = shutil.copytree(EXTENSION, tmp_path / "extension")
    text = (copy / "content.js").read_text(encoding="utf-8")
    assert 'mode: "closed"' in text
    (copy / "content.js").write_text(text.replace('mode: "closed"', 'mode: "open"'), encoding="utf-8")
    with sync_api.sync_playwright() as playwright:
        context = playwright.chromium.launch_persistent_context(
            str(tmp_path / "profile"),
            channel="chromium",
            args=[f"--disable-extensions-except={copy}", f"--load-extension={copy}"],
        )
        yield Browser(context)
        context.close()


def test_extension_cannot_reach_other_sites():
    manifest = json.loads((EXTENSION / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["permissions"] == ["storage"] and "host_permissions" not in manifest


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

    page = browser.context.new_page()
    page.goto(browser.base + "app.html#settings")
    page.get_by_text("iş için mi kullanacaksınız").wait_for()
    page.get_by_label("Alan adı").fill("gmail.com")
    page.get_by_role("button", name="Ekle").click()
    page.get_by_role("alert").get_by_text("herkese açık").wait_for()
    page.get_by_label("Alan adı").fill("@Firma.com.tr")
    page.get_by_role("button", name="Ekle").click()
    page.locator("#domains").get_by_text("@firma.com.tr").wait_for()
    assert page.locator("#welcome").is_hidden()

    browser.check().get_by_text("Şirketinizden, kimliği doğrulandı").wait_for()
    # A source that belongs to another sender is not used.
    browser.source = SOURCE.format(sender="someone@example.com")
    browser.check().get_by_text("ama doğrulanamadı").wait_for()

    unverified, verified, before = browser.stored()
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
