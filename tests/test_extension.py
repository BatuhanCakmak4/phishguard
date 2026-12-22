"""Runs the extension in a real Chromium against stand-ins for the Gmail and Outlook pages.

Needs ``pip install playwright && playwright install chromium``; skipped otherwise. The pages only
imitate the parts listed in extension/gmail.js, extension/gmail-original.js and extension/outlook.js.
"""

import json
import re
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
SAFE_LINK = "https://eur01.safelinks.protection.outlook.com/?url="
OUTLOOK = """<!doctype html><meta charset="utf-8"><div id="ReadingPaneContainerId">
<div role="heading" id="CONV_AAQk_SUBJECT" title="Verify your account"><span>Verify your account</span></div>
<div class="message"><div role="heading" id="MSG_AAMk1_FROM">{sender}</div>
<div><div id="UniqueMessageBody_1" role="document"><div>{body}</div></div></div></div></div>"""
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

    def answer_outlook(self, route):
        self.requests.append(route.request.url)
        page = OUTLOOK.format(sender=self.sender, body=self.body)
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
            locale="tr-TR",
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
    [before] = browser.stored()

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
    page.get_by_label("Alan adı").fill("firma.com.tr")
    page.get_by_role("button", name="Ekle").click()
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
