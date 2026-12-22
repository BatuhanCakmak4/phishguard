"""IT panel: steps of the sign-in, roles, managing users."""

import sqlite3
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient

from phishguard.panel import app as panel
from phishguard.panel import cli, security, two_step
from phishguard.panel.accounts import COOKIE
from phishguard.panel.store import LastAdmin, Store

LOCAL = "http://127.0.0.1"
PASSWORD = "uzun-bir-parola"
OWN = {"X-PhishGuard": "1"}
START = 1_800_000_000


@pytest.fixture
def clock(monkeypatch):
    """The time that codes are made from. Only this one moves, sessions use the real time."""

    class Clock:
        now = START

        def time(self):
            return self.now

    clock = Clock()
    monkeypatch.setattr(two_step, "time", clock)
    return clock


@pytest.fixture
def app(tmp_path, clock):
    app = panel.create_app(tmp_path / "panel.db", ["127.0.0.1", "localhost"])
    for name, role in (("deniz", "admin"), ("ada", "analyst"), ("veli", "viewer")):
        app.state.store.add_user(name, PASSWORD, role)
    return app


@pytest.fixture
def store(app) -> Store:
    return app.state.store


def visitor(app) -> TestClient:
    return TestClient(app, base_url=LOCAL, headers=OWN)


def post(client, path, **body):
    return client.post(f"/api/panel{path}", json=body)


def code(secret, clock, later=0) -> str:
    return two_step.code_at(secret, int(clock.now) // 30 + later)


def enroll(client, clock) -> str:
    secret = post(client, "/two-step/start").json()["secret"]
    assert post(client, "/two-step/confirm", code=code(secret, clock)).json() == {"step": None}
    return secret


def sign_in(app, clock, name):
    client = visitor(app)
    assert post(client, "/login", name=name, password=PASSWORD).json() == {"step": "setup"}
    client.secret = enroll(client, clock)
    clock.now += 60
    return client


@pytest.fixture
def admin(app, clock):
    return sign_in(app, clock, "deniz")


def panel_endpoints(app) -> set[tuple[str, str]]:
    return {
        (method.upper(), path.removeprefix("/api/panel"))
        for path, methods in app.openapi()["paths"].items()
        if path.startswith("/api/panel/")
        for method in methods
    }


def test_codes_match_the_standard():
    # RFC 6238, appendix B (the last six digits)
    secret = "GEZDGNBVGY3TQOJQGEZDGNBVGY3TQOJQ"
    for moment, expected in ((59, "287082"), (1111111109, "081804"), (20000000000, "353130")):
        assert two_step.code_at(secret, moment // 30) == expected


def test_first_sign_in_sets_up_the_app(app, clock):
    client = visitor(app)
    assert post(client, "/login", name="deniz", password=PASSWORD).json() == {"step": "setup"}
    assert client.get("/api/panel/me").status_code == 401
    assert post(client, "/two-step/confirm", code="123456").status_code == 409  # nothing to confirm yet
    setup = post(client, "/two-step/start").json()
    assert len(setup["qr"]) == len(setup["qr"][0]) and set("".join(setup["qr"])) == {"0", "1"}
    assert post(client, "/two-step/confirm", code="000000").status_code == 403
    assert client.get("/api/panel/me").status_code == 401
    assert post(client, "/two-step/confirm", code=code(setup["secret"], clock)).status_code == 200
    assert client.get("/api/panel/me").json() == {
        "user": "deniz", "role": "admin", "drills": False, "two_step": True
    }  # fmt: skip


def test_unfinished_sign_in_opens_nothing(app, store, clock, admin):
    store.set_password("ada", PASSWORD, temporary=True)
    waiting = {}
    for name, step in (("deniz", "code"), ("ada", "password"), ("veli", "setup")):
        waiting[name] = visitor(app)
        assert post(waiting[name], "/login", name=name, password=PASSWORD).json() == {"step": step}
    allowed = {"/login", "/login/code", "/login/password", "/logout", "/two-step/start", "/two-step/confirm"}
    checked = 0
    for method, path in panel_endpoints(app):
        if path in allowed:
            continue
        url = "/api/panel" + path.replace("{number}", "1").replace("{key_id}", "1")
        for name, client in waiting.items():
            assert client.request(method, url).status_code == 401, (name, method, path)
        checked += 1
    assert checked >= 20
    # No step can be skipped by asking for a later one.
    assert post(waiting["deniz"], "/two-step/start").status_code == 409
    assert post(waiting["deniz"], "/two-step/confirm", code="123456").status_code == 409
    assert post(waiting["deniz"], "/login/password", new="baska-uzun-parola").status_code == 409
    assert post(waiting["ada"], "/two-step/start").status_code == 409


def test_code_is_needed_and_works_once(app, clock, admin):
    client = visitor(app)
    assert post(client, "/login", name="deniz", password=PASSWORD).json() == {"step": "code"}
    before = client.cookies[COOKIE]
    good = code(admin.secret, clock)
    assert post(client, "/login/code", code="12345").status_code == 403
    assert post(client, "/login/code", code=code(admin.secret, clock, later=-5)).status_code == 403
    assert post(client, "/login/code", code=f"{good[:3]} {good[3:]}").json() == {"step": None}
    assert client.get("/api/panel/me").status_code == 200
    assert client.cookies[COOKIE] != before
    old = TestClient(app, base_url=LOCAL, headers=OWN, cookies={COOKIE: before})
    assert post(old, "/login/code", code=code(admin.secret, clock, later=1)).status_code == 401
    second = visitor(app)
    post(second, "/login", name="deniz", password=PASSWORD)
    assert post(second, "/login/code", code=good).status_code == 403


def test_one_code_opens_one_session_at_the_same_moment(app, store, clock, admin):
    good = code(admin.secret, clock)
    with ThreadPoolExecutor(8) as pool:
        assert sum(pool.map(lambda _: store.use_code("deniz", good), range(16))) == 1


def test_guessing_codes_is_stopped(app, store, clock, admin):
    clients = [visitor(app) for _ in range(3)]
    for client in clients:
        post(client, "/login", name="deniz", password=PASSWORD)
    with ThreadPoolExecutor(12) as pool:  # all at once must not get past the limit either
        answers = list(pool.map(lambda n: post(clients[n % 3], "/login/code", code="000000"), range(30)))
    assert sorted(a.status_code for a in answers) == [403] * 10 + [429] * 20
    blocked = post(clients[0], "/login/code", code=code(admin.secret, clock))
    assert blocked.status_code == 429 and int(blocked.headers["retry-after"]) > 0
    assert sum(e["action"] == "wrong_code" for e in store.log()) == 10


def test_guessing_passwords_at_once_is_stopped(app):
    client = visitor(app)
    with ThreadPoolExecutor(12) as pool:
        answers = list(pool.map(lambda _: post(client, "/login", name="deniz", password="x"), range(20)))
    assert sum(a.status_code == 403 for a in answers) == 10


def test_moving_to_another_phone_needs_password_and_code(app, clock, admin):
    now = code(admin.secret, clock)
    assert post(admin, "/two-step/start").status_code == 403
    assert post(admin, "/two-step/start", password=PASSWORD).status_code == 403
    assert post(admin, "/two-step/start", password="x", code=now).status_code == 403
    setup = post(admin, "/two-step/start", password=PASSWORD, code=now).json()
    other = visitor(app)  # until the new app is confirmed, the old one counts
    post(other, "/login", name="deniz", password=PASSWORD)
    assert post(other, "/login/code", code=code(admin.secret, clock, later=1)).status_code == 200
    assert post(admin, "/two-step/confirm", code=code(setup["secret"], clock)).status_code == 200
    assert admin.get("/api/panel/me").status_code == 200
    assert other.get("/api/panel/me").status_code == 401


def test_new_user_gets_a_temporary_password(app, store, clock, admin):
    answer = post(admin, "/users", name=" Ayse@Firma.example ", role="analyst", drills=True)
    given = answer.json()
    assert answer.status_code == 201 and given["name"] == "ayse@firma.example"
    client = visitor(app)
    login = {"name": given["name"], "password": given["password"]}
    assert post(client, "/login", **login).json() == {"step": "password"}
    assert post(client, "/login/password", new=given["password"]).status_code == 422
    assert post(client, "/login/password", new="kisa").status_code == 422
    assert post(client, "/login/password", new="aaaaaaaaaaaaaa").status_code == 422
    assert post(client, "/login/password", new="kendi-uzun-parolam").json() == {"step": "setup"}
    enroll(client, clock)
    me = client.get("/api/panel/me").json()
    assert me["role"] == "analyst" and me["drills"] is True
    assert post(visitor(app), "/login", **login).status_code == 403
    listed = {u["name"]: u for u in admin.get("/api/panel/users").json()["items"]}[given["name"]]
    assert listed["password"] == "own" and listed["two_step"] and listed["drills"] and listed["last_login"]


def test_temporary_password_expires(app, store, admin):
    given = post(admin, "/users", name="ayse", role="viewer").json()
    with sqlite3.connect(store.path) as db:
        old = (datetime.now(UTC) - timedelta(minutes=1)).isoformat(timespec="seconds")
        db.execute("UPDATE users SET temporary_until = ? WHERE name = 'ayse'", (old,))
    answer = post(visitor(app), "/login", name="ayse", password=given["password"])
    assert answer.status_code == 403 and "süresi doldu" in answer.json()["detail"]
    assert "süresi" not in post(visitor(app), "/login", name="ayse", password="x").json()["detail"]


@pytest.mark.parametrize("name", ["", "a", "iki kelime", "<b>x</b>", "a\nb", "x" * 101, "а" * 5])
def test_bad_names_are_refused(admin, name):
    assert post(admin, "/users", name=name, role="viewer").status_code == 422


def test_name_is_taken_once(admin, store):
    assert post(admin, "/users", name="ADA", role="admin").status_code == 409
    assert store.user("ada")["role"] == "analyst"


# What each role may do. Everything that is not listed here is open to everybody who is signed in.
ANALYST = {("POST", "/reports/{number}/status")}
ADMIN = {
    ("DELETE", "/reports/{number}"), ("POST", "/reports/delete-reporter"),
    ("GET", "/settings"), ("POST", "/settings"), ("POST", "/keys"), ("DELETE", "/keys/{key_id}"),
    ("GET", "/users"), ("POST", "/users"), ("POST", "/users/change"), ("POST", "/users/password"),
    ("POST", "/users/two-step"), ("POST", "/users/remove"),
}  # fmt: skip
EVERYBODY = {
    ("GET", "/me"), ("POST", "/password"), ("GET", "/summary"), ("GET", "/reports"),
    ("GET", "/reports/{number}"), ("POST", "/login"), ("POST", "/login/code"), ("POST", "/login/password"),
    ("POST", "/logout"), ("POST", "/two-step/start"), ("POST", "/two-step/confirm"),
}  # fmt: skip


def test_roles(app, clock):
    endpoints = {e for e in panel_endpoints(app) if not e[1].startswith("/drills")}
    assert endpoints == ANALYST | ADMIN | EVERYBODY  # a new one has to be placed on purpose
    for name, refused in (("veli", ANALYST | ADMIN), ("ada", ADMIN), ("deniz", set())):
        client = sign_in(app, clock, name)
        for method, path in ANALYST | ADMIN:
            url = "/api/panel" + path.replace("{number}", "1").replace("{key_id}", "1")
            status = client.request(method, url).status_code
            assert (status == 403) == ((method, path) in refused), (name, method, path, status)
        for path in ("me", "summary", "reports", "drills"):
            assert client.get(f"/api/panel/{path}").status_code == 200


def test_role_change_works_at_once(app, clock, admin):
    ada = sign_in(app, clock, "ada")
    assert ada.get("/api/panel/settings").status_code == 403
    assert post(admin, "/users/change", name="ada", role="admin", drills=True).status_code == 204
    assert ada.get("/api/panel/settings").status_code == 200
    assert ada.get("/api/panel/drills").json()["manager"] is True
    assert post(admin, "/users/change", name="ada", role="viewer", drills=True).status_code == 204
    assert ada.get("/api/panel/settings").status_code == 403
    assert ada.get("/api/panel/drills").json()["manager"] is False


def test_removed_user_is_out_at_once(app, store, clock, admin):
    ada = sign_in(app, clock, "ada")
    assert post(admin, "/users/remove", name="ada").status_code == 204
    assert ada.get("/api/panel/me").status_code == 401
    assert post(visitor(app), "/login", name="ada", password=PASSWORD).status_code == 403
    assert post(admin, "/users/remove", name="ada").status_code == 404


def test_helping_somebody_back_in(app, clock, admin):
    ada = sign_in(app, clock, "ada")
    given = post(admin, "/users/password", name="ada").json()
    assert ada.get("/api/panel/me").status_code == 401
    client = visitor(app)
    # A new password alone does not get around the phone.
    assert post(client, "/login", **given).json() == {"step": "code"}
    assert post(admin, "/users/two-step", name="ada").status_code == 204
    assert post(client, "/login", **given).json() == {"step": "password"}


def test_reset_by_an_administrator_ends_the_waiting_time(app, clock, admin):
    sign_in(app, clock, "ada")
    client = visitor(app)
    post(client, "/login", name="ada", password=PASSWORD)
    for _ in range(10):
        post(client, "/login/code", code="000000")
    assert post(client, "/login/code", code="000000").status_code == 429
    given = post(admin, "/users/password", name="ada").json()
    post(client, "/login", **given)
    assert post(client, "/login/code", code="000000").status_code == 403


def test_nobody_can_lock_the_panel(admin, store):
    for path, extra in (
        ("remove", {}), ("password", {}), ("two-step", {}), ("change", {"role": "viewer", "drills": False})
    ):  # fmt: skip
        assert post(admin, f"/users/{path}", name="deniz", **extra).status_code == 409
    # Two administrators who remove each other at the same moment: the store has the last word.
    for change in (lambda: store.remove_user("deniz"), lambda: store.set_role("deniz", "analyst")):
        with pytest.raises(LastAdmin):
            change()
    assert store.user("deniz")["role"] == "admin"
    assert post(admin, "/users/change", name="deniz", role="admin", drills=True).status_code == 204


def test_changes_are_recorded(admin):
    given = post(admin, "/users", name="ayse", role="viewer").json()
    post(admin, "/users/change", name="ayse", role="analyst", drills=False)
    post(admin, "/users/remove", name="ayse")
    post(admin, "/reports/delete-reporter", reporter="gizli@firma.example")
    data = admin.get("/api/panel/users")
    log = [(e["user"], e["action"], e["detail"]) for e in data.json()["log"]]
    assert log[:4] == [
        ("deniz", "reporter_deleted", "0 bildirim"),
        ("deniz", "user_removed", "ayse"),
        ("deniz", "role_changed", "ayse, analyst"),
        ("deniz", "user_added", "ayse, viewer"),
    ]
    for secret in (given["password"], admin.secret, "scrypt$", "gizli@"):
        assert secret not in data.text


def test_users_from_before_roles_keep_their_rights(tmp_path):
    path = tmp_path / "old.db"
    with sqlite3.connect(path) as db:
        db.executescript(
            "CREATE TABLE users (name TEXT PRIMARY KEY, password TEXT NOT NULL);"
            "CREATE TABLE sessions (token TEXT PRIMARY KEY, user TEXT NOT NULL REFERENCES users (name)"
            " ON DELETE CASCADE, expires_at TEXT NOT NULL);"
        )
        db.execute("INSERT INTO users VALUES ('eski', ?)", (security.hash_password(PASSWORD),))
        db.execute("INSERT INTO sessions VALUES ('x', 'eski', '2999')")
    for _ in range(2):  # opening it again changes nothing
        store = Store(path)
        store.add_user("yeni", PASSWORD, "viewer")
        assert {u["name"]: u["role"] for u in store.users()} == {"eski": "admin", "yeni": "viewer"}
    client = visitor(panel.create_app(path, ["127.0.0.1"]))
    assert post(client, "/login", name="eski", password=PASSWORD).json() == {"step": "setup"}


def test_command_line_helps_when_nobody_can_sign_in(tmp_path, monkeypatch):
    db = tmp_path / "panel.db"

    def run(*args, password=PASSWORD):
        monkeypatch.setattr("sys.stdin", __import__("io").StringIO(password + "\n"))
        return cli.main(["--db", str(db), *args])

    assert run("add-user", "deniz") == run("add-user", "ada", "--role", "viewer") == 0
    store = Store(db)
    store.set_two_step("ada", two_step.new_secret())
    assert run("add-user", "ada", password="yeni-uzun-parola") == 0  # a new password changes nothing else
    assert store.user("ada")["role"] == "viewer" and store.user("ada")["totp"]
    assert run("reset-two-step", "ada") == 0 and store.user("ada")["totp"] is None
    assert run("reset-two-step", "yok") == 1
    assert run("drills", "ada") == 1  # a viewer
    assert run("add-user", "deniz", "--role", "viewer") == 1  # the last administrator


def test_rate_limits_hold_against_many_names():
    limiter = security.RateLimiter(names=100)
    for _ in range(3):
        limiter.add("target")
    for n in range(80):
        limiter.add(f"noise{n}")
    limiter.add("target")
    for n in range(60):
        limiter.add(f"more{n}")
    assert limiter.retry_after("target", 4, 60) > 0
    assert len(limiter._events) <= 100


def test_limits_look_back_as_far_as_each_asks(monkeypatch):
    now = [1000.0]
    monkeypatch.setattr(security.time, "monotonic", lambda: now[0])
    limiter = security.RateLimiter()
    for _ in range(3):
        assert limiter.take([("a", 3, 60), ("b", 4, 3600)]) == 0
    assert limiter.take([("a", 3, 60), ("b", 4, 3600)]) == 60 + 1
    now[0] += 61
    assert limiter.take([("a", 3, 60), ("b", 4, 3600)]) == 0
    assert limiter.take([("a", 3, 60), ("b", 4, 3600)]) > 3000


def test_one_ipv6_connection_counts_as_one():
    assert security.network("2001:db8::1") == security.network("2001:db8::ffff:2")
    assert security.network("2001:db8::1") != security.network("2001:db8:0:1::1")
    assert security.network("::ffff:192.0.2.1") == "192.0.2.1"
    assert security.network("::1") == "::/64"
    assert security.network("testclient") == "testclient"


def test_real_clock_is_used():
    secret = two_step.new_secret()
    assert two_step.matching_step(secret, two_step.code_at(secret, int(time.time()) // 30))
