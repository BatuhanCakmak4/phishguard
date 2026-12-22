"""Runs the Gmail extension in a real Chromium against a stand-in Gmail page and a real server.

Needs ``pip install playwright && playwright install chromium``; skipped otherwise. The page only
imitates the parts of Gmail's markup listed in extension/extract.js.
"""

import shutil
import socket
import threading
import time
from pathlib import Path

import pytest
import uvicorn

from phishguard.api.app import create_app

sync_api = pytest.importorskip("playwright.sync_api")
EXTENSION = Path(__file__).parents[1] / "extension"

# The CSP is as strict as Gmail's: no inline style or script, and Trusted Types.
CSP = "default-src 'none'; script-src 'none'; style-src 'none'; require-trusted-types-for 'script'"
PAGE = """<!doctype html><meta charset="utf-8"><h2 class="hP">Verify your account</h2>
<div class="adn ads" id="first">
<span class="gD" email="help@evil.example" name="PayPal &quot;Support&quot;">P</span>
<div class="ii gt"><div class="a3s aiL">Your account has been suspended, click here now
<img src="https://tracker.example/pixel?id=secret">
<a href="https://www.google.com/url?q=http://paypal.com.evil.example/login&amp;sa=D"
 data-saferedirecturl="https://www.google.com/url?q=http://paypal.com.evil.example/login&amp;sa=D">www.paypal.com</a>
<span style="display:none">meeting notes agenda</span><b>&lt;img src=x onerror=alert(1)&gt;</b>
<div class="ajR">trimmed-button</div></div></div></div>
<div class="adn ads" id="collapsed"><span class="gD" email="a@example.com">A</span></div>"""


@pytest.fixture
def server(detector, tmp_path):
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        port = probe.getsockname()[1]
    app = create_app(detector, tmp_path / "db.sqlite", tmp_path)
    instance = uvicorn.Server(uvicorn.Config(app, port=port, log_level="error"))
    thread = threading.Thread(target=instance.run, daemon=True)
    thread.start()
    deadline = time.time() + 10
    while not instance.started and time.time() < deadline:
        time.sleep(0.05)
    assert instance.started
    yield instance, port, app
    instance.should_exit = True
    thread.join(10)


@pytest.fixture
def gmail(server, tmp_path):
    # Port 8000 may be in use by the developer's own server, so a copy points to the test server.
    # The copy also opens the shadow root, which is closed to the page in the real extension.
    copy = shutil.copytree(EXTENSION, tmp_path / "extension")
    for name, old, new in (
        ("background.js", "127.0.0.1:8000", f"127.0.0.1:{server[1]}"),
        ("content.js", 'mode: "closed"', 'mode: "open"'),
    ):
        text = (copy / name).read_text(encoding="utf-8")
        assert old in text
        (copy / name).write_text(text.replace(old, new), encoding="utf-8")
    with sync_api.sync_playwright() as playwright:
        context = playwright.chromium.launch_persistent_context(
            str(tmp_path / "profile"),
            channel="chromium",
            args=[f"--disable-extensions-except={copy}", f"--load-extension={copy}"],
        )
        context.set_default_timeout(10_000)
        context.route(
            "https://mail.google.com/**",
            lambda route: route.fulfill(
                body=PAGE, content_type="text/html", headers={"Content-Security-Policy": CSP}
            ),
        )
        page = context.new_page()
        page.goto("https://mail.google.com/mail/u/0/")
        yield page
        context.close()


def test_check_shows_score_and_reasons(gmail, server):
    gmail.get_by_role("button", name="Kontrol et").click()
    gmail.get_by_text("/ 100").wait_for()
    result = server[2].state.history.get(1)
    assert result["source"] == "gmail"
    assert result["email"]["from"] == '"PayPal  Support" <help@evil.example>'
    assert result["email"]["subject"] == "Verify your account"
    # Hidden text, images and Gmail's own buttons are gone; mark-up in the text stays text.
    body = result["email"]["body"]
    assert "<img src=x onerror=alert(1)>" in body
    assert not any(word in body for word in ("agenda", "tracker", "trimmed-button"))
    urls = result["modules"]["url"]["details"]["urls"]
    assert urls[0]["url"] == "http://paypal.com.evil.example/login"  # not the google.com redirect
    assert gmail.locator(".card li").count() >= 2
    assert gmail.locator(".card img").count() == 0

    link = gmail.get_by_role("link", name="Neden? Açıklamayı aç")
    with gmail.context.expect_page() as opened:
        link.click()
    report = opened.value.locator("#report")
    report.get_by_text("Bu kesin bir sonuç değildir.").wait_for()
    report.get_by_text("Görünen adres ile gerçek adres farklı").first.wait_for()
    assert opened.value.locator("#form").is_hidden()


def test_button_follows_gmail_page_changes(gmail):
    buttons = gmail.get_by_role("button", name="Kontrol et")
    buttons.wait_for()
    assert buttons.count() == 1  # the collapsed message has no body yet
    gmail.evaluate(
        """() => { const body = document.createElement('div'); body.className = 'a3s';
        body.textContent = 'Lunch on Thursday'; document.querySelector('#collapsed').append(body); }"""
    )
    buttons.nth(1).wait_for()
    gmail.wait_for_timeout(500)
    assert buttons.count() == 2


def test_stopped_server_is_explained(gmail, server):
    server[0].should_exit = True
    time.sleep(1)
    gmail.get_by_role("button", name="Kontrol et").click()
    gmail.get_by_role("alert").get_by_text("ulaşılamadı").wait_for()
    assert gmail.get_by_role("button", name="Kontrol et").is_enabled()
