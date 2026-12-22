"""IT panel: what the extension sends, sign-in, deletion."""

import json
import shutil
import sqlite3
import subprocess
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from uuid import uuid4

import pytest
from fastapi.testclient import TestClient

from phishguard.panel import app as panel
from phishguard.panel import cli
from phishguard.panel.accounts import COOKIE
from phishguard.panel.store import Store

LOCAL = "http://127.0.0.1"
PASSWORD = "uzun-bir-parola"
OWN = {"X-PhishGuard": "1"}


@pytest.fixture
def app(tmp_path):
    app = panel.create_app(tmp_path / "panel.db", ["127.0.0.1", "localhost"], one_step_users={"deniz"})
    app.state.store.add_user("deniz", PASSWORD, "admin")
    return app


@pytest.fixture
def store(app) -> Store:
    return app.state.store


@pytest.fixture
def employee(app, store):
    """The extension: has a key, no session."""
    return TestClient(app, base_url=LOCAL, headers={"Authorization": f"Bearer {store.add_key('test')}"})


@pytest.fixture
def admin(app):
    client = TestClient(app, base_url=LOCAL, headers=OWN)
    assert client.post("/api/panel/login", json={"name": "Deniz", "password": PASSWORD}).status_code == 200
    return client


def report(**changes) -> dict:
    email = {
        "subject": "Fatura",
        "from": '"Muhasebe" <muhasebe@example.net>',
        "body": "Ödeme için tıklayın",
        "links": [{"url": "https://example.net/giris", "text": None}],
        "attachments": ["fatura.pdf.html"],
        "headers": {"reply-to": ["x@example.org"]},
    } | changes.pop("email", {})
    reason = {"module": "url", "code": "no_https", "severity": "low", "title": "HTTPS yok", "detail": ""}
    return {
        "id": str(uuid4()),
        "reporter": "Ayse@Example.com",
        "note": "Bu siparişi biz vermedik.",
        "source": "gmail",
        "extension_version": "1.7.0",
        "email": email,
        "assessment": {"score": 12.5, "category": "Legitimate", "reasons": [reason]},
    } | changes


def counts(day: date, batch: str | None = None, **changes) -> dict:
    numbers = {"checked": 10, "phishing": 2, "suspicious": 1, "unknown": 0, "false_alarms": 1}
    return {
        "day": day.isoformat(),
        "batch": batch or str(uuid4()),
        **numbers,
        "methods": {"no_https": 2},
        **changes,
    }


def test_report_reaches_the_panel(employee, admin):
    sent = report()
    answer = employee.post("/api/v1/reports", json=sent)
    assert answer.status_code == 201 and answer.json()["id"] == sent["id"]
    listing = admin.get("/api/panel/reports").json()
    assert listing["total"] == listing["waiting"] == 1
    seen = admin.get(f"/api/panel/reports/{listing['items'][0]['number']}").json()
    assert seen["email"] == sent["email"]
    assert seen["assessment"] == sent["assessment"]
    assert seen["reporter"] == "ayse@example.com"
    assert seen["status"] == "new"


def test_retry_is_stored_once(employee, admin):
    sent = report()
    first, second = (employee.post("/api/v1/reports", json=sent) for _ in range(2))
    assert (first.status_code, second.status_code) == (201, 200)
    assert first.json() == second.json()
    assert admin.get("/api/panel/reports").json()["total"] == 1


def test_unchecked_email_and_unknown_fields_are_accepted(employee):
    assert employee.post("/api/v1/reports", json=report(assessment=None, later="x")).status_code == 201


@pytest.mark.parametrize(
    "changes",
    [
        {"id": "1"},
        {"source": "fax"},
        {"note": "x" * 1_001},
        {"email": {"body": "x" * 100_001}},
        {"email": {"attachments": ["x"] * 51}},
        {"assessment": {"score": 101, "category": "Phishing"}},
        {"email": {"subject": "\ud800"}},
    ],
)
def test_bad_reports_are_refused_without_repeating_them(employee, admin, changes):
    answer = employee.post("/api/v1/reports", content=json.dumps(report(**changes)))
    assert answer.status_code == 422
    assert "Muhasebe" not in answer.text and "xxxx" not in answer.text
    assert admin.get("/api/panel/reports").json()["total"] == 0


def test_large_requests_are_refused(employee):
    assert employee.post("/api/v1/reports", content=b"x" * (panel.MAX_BODY + 1)).status_code == 413
    assert employee.post("/api/v1/reports", content=iter([b"{}"])).status_code == 411


def test_key_is_needed_and_can_only_send(app, employee, admin):
    stranger = TestClient(app, base_url=LOCAL)
    for headers in ({}, {"Authorization": "Bearer pg_wrong"}, {"Authorization": "Basic x"}):
        assert stranger.get("/api/v1/ping", headers=headers).status_code == 401
        assert stranger.post("/api/v1/reports", json=report(), headers=headers).status_code == 401
    assert employee.get("/api/v1/ping").json() == {"status": "ok", "api": 1}
    for path in ("reports", "reports/1", "summary", "settings", "me"):
        assert employee.get(f"/api/panel/{path}").status_code == 401
    # A session does not replace the key either.
    assert admin.post("/api/v1/reports", json=report()).status_code == 401


OPEN = ("/api/panel/login", "/api/panel/logout")


def test_every_panel_endpoint_needs_a_session(app):
    stranger = TestClient(app, base_url=LOCAL, headers=OWN)
    checked = 0
    for path, methods in app.openapi()["paths"].items():  # app.routes leaves out included routers
        if not path.startswith("/api/panel/") or path in OPEN:
            continue
        for method in methods:
            url = path.replace("{number}", "1").replace("{key_id}", "1")
            assert stranger.request(method, url).status_code == 401, (method, path)
            checked += 1
    assert checked >= 30


def test_revoked_key_stops_working(employee, admin):
    key = admin.get("/api/panel/settings").json()["keys"][0]
    assert "token" not in key
    assert admin.delete(f"/api/panel/keys/{key['id']}").status_code == 204
    assert employee.get("/api/v1/ping").status_code == 401


def test_cross_origin_only_for_the_extension(app):
    client = TestClient(app, base_url=LOCAL)
    ask = {"Origin": "chrome-extension://abc", "Access-Control-Request-Method": "POST"}
    allowed = client.options("/api/v1/reports", headers=ask)
    assert allowed.status_code == 204
    assert allowed.headers["access-control-allow-origin"] == "*"
    assert "Authorization" in allowed.headers["access-control-allow-headers"]
    assert client.get("/api/v1/ping").headers["access-control-allow-origin"] == "*"  # errors are readable
    refused = client.options("/api/panel/reports", headers=ask)
    assert "access-control-allow-origin" not in refused.headers


def test_changes_need_the_own_header_and_a_known_host(app, admin):
    del admin.headers["X-PhishGuard"]
    assert admin.post("/api/panel/logout").status_code == 403
    assert admin.get("/api/panel/me").status_code == 200
    assert TestClient(app, base_url="http://evil.example").get("/").status_code == 400


def test_session_cookie(app):
    client = TestClient(app, base_url=LOCAL, headers=OWN)
    login = {"name": "deniz", "password": PASSWORD}
    local = client.post("/api/panel/login", json=login).headers["set-cookie"].lower()
    assert "httponly" in local and "samesite=strict" in local and "secure" not in local
    remote_app = panel.create_app(app.state.store.path, ["panel.example"], one_step_users={"deniz"})
    remote = TestClient(remote_app, base_url="http://panel.example", headers=OWN)  # behind an HTTPS proxy
    cookie = remote.post("/api/panel/login", json=login).headers["set-cookie"]
    assert cookie.startswith("__Host-") and "Secure" in cookie and "Path=/;" in cookie


def test_wrong_passwords_are_slowed_down(app):
    client = TestClient(app, base_url=LOCAL, headers=OWN)
    for _ in range(10):
        assert client.post("/api/panel/login", json={"name": "deniz", "password": "x"}).status_code == 403
    blocked = client.post("/api/panel/login", json={"name": "deniz", "password": PASSWORD})
    assert blocked.status_code == 429 and int(blocked.headers["retry-after"]) > 0


def test_password_change_ends_other_sessions(app, admin):
    other = TestClient(app, base_url=LOCAL, headers=OWN)
    other.post("/api/panel/login", json={"name": "deniz", "password": PASSWORD})
    change = {"current": PASSWORD, "new": "baska-uzun-parola"}
    assert admin.post("/api/panel/password", json=change | {"current": "x"}).status_code == 403
    assert admin.post("/api/panel/password", json=change).status_code == 204
    assert admin.get("/api/panel/me").status_code == 200
    assert other.get("/api/panel/me").status_code == 401


def test_logout_ends_the_session_on_the_server(app, admin):
    cookie = admin.cookies[COOKIE]
    admin.post("/api/panel/logout")
    again = TestClient(app, base_url=LOCAL, cookies={COOKIE: cookie})
    assert again.get("/api/panel/me").status_code == 401


def test_decision_covers_copies_of_the_same_email(employee, admin):
    copy = {"subject": "  fatura ", "from": "muhasebe@example.net"}  # other name, same address and subject
    for changes in ({}, {"email": copy, "reporter": "ali@example.com"}, {"email": {"subject": "Başka"}}):
        employee.post("/api/v1/reports", json=report(**changes))
    items = admin.get("/api/panel/reports").json()["items"]
    assert [i["copies"] for i in items] == [1, 2, 2]
    change = {"status": "malicious", "copies": True}
    assert admin.post(f"/api/panel/reports/{items[2]['number']}/status", json=change).status_code == 204
    assert admin.get("/api/panel/reports?status=malicious").json()["total"] == 2
    assert admin.get("/api/panel/reports?status=new").json()["total"] == 1
    seen = admin.get(f"/api/panel/reports/{items[1]['number']}").json()
    assert seen["handled_by"] == "deniz" and len(seen["others"]) == 1
    assert admin.get("/api/panel/reports", params={"q": "ALI@"}).json()["total"] == 1
    assert admin.get("/api/panel/reports", params={"q": "%"}).json()["total"] == 0


def test_deleted_reports_leave_the_disk(employee, admin, store):
    secret = "gizli-kelime-81723"
    employee.post("/api/v1/reports", json=report(email={"body": secret * 50}))
    employee.post("/api/v1/reports", json=report(note=secret))
    files = [store.path, store.path.with_name("panel.db-wal")]
    on_disk = lambda: any(secret.encode() in f.read_bytes() for f in files if f.exists())  # noqa: E731
    assert on_disk()
    assert admin.delete("/api/panel/reports/1").status_code == 204
    assert admin.delete("/api/panel/reports/1").status_code == 404
    answer = admin.post("/api/panel/reports/delete-reporter", json={"reporter": "ayse@example.com"})
    assert answer.json() == {"deleted": 1}
    assert not on_disk()


def test_old_reports_are_purged(employee, admin, store):
    employee.post("/api/v1/reports", json=report())
    employee.post("/api/v1/reports", json=report())
    old = (datetime.now(UTC) - timedelta(days=40)).isoformat(timespec="seconds")
    with sqlite3.connect(store.path) as db:
        db.execute("UPDATE reports SET received_at = ? WHERE number = 1", (old,))
    store.purge()
    assert admin.get("/api/panel/reports").json()["total"] == 2
    assert admin.post("/api/panel/settings", json={"report_days": 30}).status_code == 204
    assert admin.get("/api/panel/reports").json()["total"] == 1
    assert admin.post("/api/panel/settings", json={"report_days": 0}).status_code == 422


def test_counts_replace_the_same_batch(employee, admin):
    today, batch = date.today(), str(uuid4())
    employee.post("/api/v1/counts", json={"days": [counts(today, batch)]})
    employee.post("/api/v1/counts", json={"days": [counts(today, batch, checked=15), counts(today)]})
    summary = admin.get("/api/panel/summary").json()
    assert summary["total"]["checked"] == 25 and summary["browsers"] == 2
    assert summary["methods"] == [{"code": "no_https", "count": 4}]
    assert batch not in json.dumps(summary)


def test_counts_outside_the_window_are_ignored(employee, admin):
    today = date.today()
    days = [counts(today - timedelta(days=n)) for n in (0, 8, 40, -5)]
    assert employee.post("/api/v1/counts", json={"days": days}).json() == {"stored": 2}
    summary = admin.get("/api/panel/summary?days=7").json()
    assert summary["total"]["checked"] == summary["previous"]["checked"] == 10
    assert len(summary["days"]) == 7


def test_counts_cannot_carry_text(employee):
    for methods in ({"Fatura: ayşe": 1}, {"no_https": "x"}, {"a" * 41: 1}):
        body = {"days": [counts(date.today(), methods=methods)]}
        assert employee.post("/api/v1/counts", json=body).status_code == 422


def test_summary_shows_what_the_score_missed(employee, admin):
    employee.post("/api/v1/reports", json=report())
    admin.post("/api/panel/reports/1/status", json={"status": "malicious"})
    summary = admin.get("/api/panel/summary").json()
    assert summary["missed"] == 1 and summary["reports"] == {"new": 0, "malicious": 1, "harmless": 0}


def test_database_holds_no_usable_secrets(employee, admin, store):
    key = admin.post("/api/panel/keys", json={"label": "x"}).json()["key"]
    dump = "\n".join(sqlite3.connect(store.path).iterdump())
    for secret in (key, admin.cookies[COOKIE], PASSWORD):
        assert secret not in dump
    assert store.path.stat().st_mode & 0o077 == 0


def test_command_line_users(tmp_path, monkeypatch, capsys):
    db = tmp_path / "panel.db"
    for password, code in (("kisa", 1), (PASSWORD, 0)):
        monkeypatch.setattr("sys.stdin", __import__("io").StringIO(password + "\n"))
        assert cli.main(["--db", str(db), "add-user", "Deniz"]) == code
    assert [(u["name"], u["role"]) for u in Store(db).users()] == [("deniz", "admin")]
    assert cli.main(["--db", str(db), "remove-user", "deniz"]) == 0
    assert cli.main(["--db", str(db), "remove-user", "deniz"]) == 1


STATIC = Path(panel.STATIC_DIR)


def test_pages_never_build_html_from_strings():
    for script in STATIC.glob("*.js"):
        text = script.read_text(encoding="utf-8")
        for name in ("innerHTML", "outerHTML", "insertAdjacentHTML", "document.write", "eval("):
            assert name not in text, (script.name, name)


@pytest.mark.skipif(shutil.which("node") is None, reason="needs Node.js")
def test_links_and_hidden_characters_are_made_harmless():
    cases = {
        "defang": {
            "https://a.example:8080/x.y?z=1.2": "hxxps://a[.]example:8080/x.y?z=1.2",
            "javascript:alert(1)": "javascript[:]alert(1)",
            "http://user@1.2.3.4/": "hxxp://user@1[.]2[.]3[.]4/",
            "www.a.example": "www[.]a[.]example",
        },
        "reveal": {"fatura\u202efdp.exe": "fatura⟨U+202E⟩fdp.exe", "a\r\nb": "a b", "❤️ 👩‍💻": "❤️ 👩‍💻"},
        "plain": {"a\u200bb\r\nc\u202e": "ab\nc"},
    }
    script = (
        f"import * as safe from {json.dumps((STATIC / 'safe.js').as_uri())};"
        "let text = ''; for await (const part of process.stdin) text += part;"
        "const cases = JSON.parse(text);"
        "console.log(JSON.stringify(Object.fromEntries(Object.entries(cases).map(([name, pairs]) =>"
        " [name, Object.fromEntries(Object.keys(pairs).map((k) => [k, safe[name](k)]))]))));"
    )
    done = subprocess.run(
        ["node", "--input-type=module", "-e", script],
        input=json.dumps(cases),
        capture_output=True,
        text=True,
        check=True,
        encoding="utf-8",
    )
    assert json.loads(done.stdout) == cases
