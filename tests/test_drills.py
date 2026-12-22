"""Phishing drills: who can be reached, what is sent, what counts. The mail server is a local stand-in."""

import shutil
import socket
import sqlite3
from datetime import UTC, datetime, timedelta
from email import message_from_bytes, policy
from uuid import uuid4

import pytest
from aiosmtpd.controller import Controller
from fastapi.testclient import TestClient

from phishguard.panel import app as panel
from phishguard.panel import cli, drill_mail, drill_templates
from phishguard.panel.accounts import COOKIE
from phishguard.panel.drill_store import DrillStore
from phishguard.panel.store import Store

PASSWORD = "uzun-bir-parola"
OWN = {"X-PhishGuard": "1"}
BASE = "https://panel.firma.example"
PEOPLE = [f"kisi{n}@firma.example" for n in range(6)]


class Inbox:
    """Keeps what arrives. Refuses the addresses in `refuse` with the given answer."""

    def __init__(self):
        self.mails, self.refuse = [], {}

    async def handle_RCPT(self, server, session, envelope, address, options):
        if address in self.refuse:
            return self.refuse[address]
        envelope.rcpt_tos.append(address)
        return "250 OK"

    async def handle_DATA(self, server, session, envelope):
        self.mails.append((envelope, message_from_bytes(envelope.content, policy=policy.default)))
        return "250 OK"


class Dns(dict):
    down = False

    def __call__(self, name):
        if self.down:
            raise drill_mail.DnsError("timeout")
        return self.get(name, [])


@pytest.fixture
def inbox():
    with socket.socket() as free:
        free.bind(("127.0.0.1", 0))
        port = free.getsockname()[1]
    box = Inbox()
    controller = Controller(box, hostname="127.0.0.1", port=port)
    controller.start()
    box.server = drill_mail.MailServer("127.0.0.1", port, "none")
    yield box
    controller.stop()


@pytest.fixture
def dns():
    return Dns()


@pytest.fixture
def app(tmp_path, inbox, dns):
    options = {"server": inbox.server, "lookup": dns, "pause": 0}
    app = panel.create_app(tmp_path / "panel.db", ["panel.firma.example"], options, {"deniz", "umut"})
    for name in ("deniz", "umut"):
        app.state.store.add_user(name, PASSWORD, "analyst")
    app.state.drills.store.set_manager("deniz", True)
    return app


def sign_in(app, name):
    client = TestClient(app, base_url=BASE, headers=OWN)
    assert client.post("/api/panel/login", json={"name": name, "password": PASSWORD}).status_code == 200
    return client


@pytest.fixture
def manager(app):
    return sign_in(app, "deniz")


@pytest.fixture
def employee(app):
    key = app.state.store.add_key("test")
    return TestClient(app, base_url=BASE, headers={"Authorization": f"Bearer {key}"})


def prove(manager, dns, *domains):
    for domain in domains:
        assert manager.post("/api/panel/drills/domains", json={"domain": domain}).status_code == 204
        code = {d["domain"]: d["code"] for d in manager.get("/api/panel/drills").json()["domains"]}[domain]
        dns[f"_phishguard.{domain}"] = ["v=spf1 -all", code]
        answer = manager.post("/api/panel/drills/domains/check", json={"domain": domain})
        assert answer.json() == {"verified": True}


def plan(**changes) -> dict:
    return {
        "name": "Aralık", "template": "parcel", "sender_domain": "firma.example", "addresses": PEOPLE
    } | changes  # fmt: skip


@pytest.fixture
def sent(app, manager, dns, inbox):
    """A drill that reached everybody: address -> link."""
    prove(manager, dns, "firma.example")
    assert manager.post("/api/panel/drills", json=plan()).status_code == 201
    app.state.drills.send_waiting()
    return {mail["To"]: link_in(mail) for _, mail in inbox.mails}


def link_in(mail) -> str:
    text = mail.get_body(("plain",)).get_content()
    return next(word for word in text.split() if word.startswith("https://"))


def reported(link, **email) -> dict:
    t = drill_templates.TEMPLATES["parcel"]
    return {
        "id": str(uuid4()), "reporter": "baskasi@firma.example", "note": "Kargom yok", "source": "gmail",
        "email": {
            "subject": t.subject, "from": f'"{t.sender}" <bildirim@firma.example>',
            "body": "\n\n".join((*t.paragraphs, t.link, t.sender)),
            "links": [{"url": link, "text": t.link}],
        } | email,
    }  # fmt: skip


def result(manager, number=1):
    return manager.get(f"/api/panel/drills/{number}").json()


def waiting(manager):
    return manager.get("/api/panel/reports").json()["waiting"]


# Who can be reached


def test_unproven_and_outside_addresses_are_refused(app, manager, dns, inbox):
    prove(manager, dns, "firma.example")
    for outsider in ("x@baska.example", "x@alt.firma.example", "x@firma.example.kotu.example"):
        answer = manager.post("/api/panel/drills", json=plan(addresses=[*PEOPLE, outsider]))
        assert answer.status_code == 422
    assert manager.post("/api/panel/drills", json=plan(sender_domain="baska.example")).status_code == 422
    test = {"template": "parcel", "sender_domain": "firma.example", "address": "x@baska.example"}
    assert manager.post("/api/panel/drills/test", json=test).status_code == 422
    app.state.drills.send_waiting()
    assert inbox.mails == [] and manager.get("/api/panel/drills").json()["items"] == []


def test_proof_is_checked_again_at_every_start(manager, dns):
    prove(manager, dns, "firma.example")
    dns.down = True
    assert manager.post("/api/panel/drills", json=plan()).status_code == 503
    dns.down = False
    dns.clear()
    assert manager.post("/api/panel/drills", json=plan()).status_code == 422
    assert manager.get("/api/panel/drills").json()["domains"][0]["verified_at"] is None


def test_code_of_another_domain_proves_nothing(manager, dns):
    prove(manager, dns, "firma.example")
    manager.post("/api/panel/drills/domains", json={"domain": "baska.example"})
    dns["_phishguard.baska.example"] = dns["_phishguard.firma.example"]
    answer = manager.post("/api/panel/drills/domains/check", json={"domain": "baska.example"})
    assert answer.json() == {"verified": False}


@pytest.mark.parametrize(
    "domain", ["gmail.com", "hotmail.com.tr", "OUTLOOK.com", "firma", "a b.com", "1.2.3.4"]
)
def test_domains_that_no_company_owns_are_refused(manager, domain):
    assert manager.post("/api/panel/drills/domains", json={"domain": domain}).status_code == 422


@pytest.mark.parametrize(
    "bad",
    ["a@firma.example\nBcc: x@y.example", "a@b@firma.example", '"a b"@firma.example', "firma.example", "@"],
)
def test_bad_addresses_are_refused(manager, dns, bad):
    prove(manager, dns, "firma.example")
    assert manager.post("/api/panel/drills", json=plan(addresses=[*PEOPLE, bad])).status_code == 422


def test_nobody_is_singled_out(manager, dns):
    prove(manager, dns, "firma.example")
    few = [*PEOPLE[:4], PEOPLE[0].upper(), f" {PEOPLE[1]} "]
    assert manager.post("/api/panel/drills", json=plan(addresses=few)).status_code == 422


def test_only_managers_start_drills_and_see_names(app, manager, sent):
    other = sign_in(app, "umut")
    assert result(other)["sent"] == len(PEOPLE)
    seen = other.get("/api/panel/drills").json()
    assert seen["domains"] == [] and seen["log"] == [] and "@" not in str(seen["items"])
    test = {"template": "parcel", "sender_domain": "firma.example", "address": PEOPLE[0]}
    for path, body in (
        ("", plan()), ("/test", test), ("/1/people", None), ("/1/stop", None), ("/1/forget", None),
        ("/domains", {"domain": "x.example"}), ("/domains/check", {"domain": "x.example"}),
        ("/domains/remove", {"domain": "firma.example"}),
    ):  # fmt: skip
        assert other.post(f"/api/panel/drills{path}", json=body).status_code == 403, path


def test_links_are_never_sent_with_http(app, dns, inbox):
    client = TestClient(app, base_url="http://panel.firma.example", headers=OWN)
    token = app.state.store.start_session("deniz", verified=False, complete=True)
    client.headers["Cookie"] = f"__Host-{COOKIE}={token}"
    prove(client, dns, "firma.example")
    assert client.post("/api/panel/drills", json=plan()).status_code == 422


# What is sent


def test_each_employee_gets_one_mail_with_an_own_link(sent, inbox, store_path):
    assert sorted(sent) == sorted(PEOPLE) and len(set(sent.values())) == len(PEOPLE)
    for envelope, mail in inbox.mails:
        assert envelope.rcpt_tos == [mail["To"]]
        assert envelope.mail_from == "bildirim@firma.example"
        assert mail["X-PhishGuard-Drill"] == "1" and mail["Auto-Submitted"] == "auto-generated"
        assert link_in(mail) in mail.get_body(("html",)).get_content()
    dump = "\n".join(sqlite3.connect(store_path).iterdump())
    assert not any(link.rsplit("/", 1)[1] in dump for link in sent.values())


@pytest.fixture
def store_path(app):
    return app.state.store.path


def test_refused_recipient_does_not_stop_the_others(app, manager, dns, inbox):
    prove(manager, dns, "firma.example")
    inbox.refuse[PEOPLE[2]] = "550 no such user"
    manager.post("/api/panel/drills", json=plan())
    app.state.drills.send_waiting()
    assert (result(manager)["sent"], result(manager)["not_sent"], result(manager)["state"]) == (5, 1, "sent")


def test_busy_server_is_tried_again_later(app, manager, dns, inbox):
    prove(manager, dns, "firma.example")
    inbox.refuse.update(dict.fromkeys(PEOPLE, "451 later"))
    manager.post("/api/panel/drills", json=plan())
    assert app.state.drills.send_waiting() == 60
    assert result(manager)["waiting"] == 6 and "451" in result(manager)["problem"]
    inbox.refuse.clear()
    app.state.drills.send_waiting()
    assert result(manager)["sent"] == 6 and result(manager)["problem"] is None
    assert len(inbox.mails) == 6


def test_unreachable_or_unencrypted_server_loses_nobody(app, manager, dns, inbox):
    prove(manager, dns, "firma.example")
    manager.post("/api/panel/drills", json=plan())
    good = app.state.drills.server
    for bad in (
        drill_mail.MailServer("127.0.0.1", 1, "none"),
        drill_mail.MailServer(good.host, good.port, "starttls", "u", "p"),
    ):
        app.state.drills.server = bad
        assert app.state.drills.send_waiting() == 60
    assert result(manager)["waiting"] == 6 and inbox.mails == []


def test_stop_and_restart(app, manager, dns, inbox, store_path):
    prove(manager, dns, "firma.example")
    manager.post("/api/panel/drills", json=plan())
    app.state.drills.send_waiting(most=2)
    app.state.drills.store.claim()  # the panel is killed while sending this one
    DrillStore(Store(store_path))
    assert result(manager)["not_sent"] == 1
    manager.post("/api/panel/drills/1/stop")
    app.state.drills.send_waiting()
    assert len(inbox.mails) == 2 and result(manager)["state"] == "stopped"


def test_trial_mail_is_marked_and_not_counted(manager, dns, inbox):
    prove(manager, dns, "firma.example")
    body = {"template": "invoice", "sender_domain": "firma.example", "address": "deniz@firma.example"}
    assert manager.post("/api/panel/drills/test", json=body).status_code == 204
    ((_, mail),) = inbox.mails
    assert mail["Subject"].startswith("[Deneme]")
    assert "faturan" in manager.get(link_in(mail)).text
    assert manager.get("/api/panel/drills").json()["items"] == []


# The page behind the link


def test_page_teaches_and_asks_for_nothing(app, manager, sent):
    visitor = TestClient(app, base_url=BASE)
    known, unknown = visitor.get(sent[PEOPLE[0]]), visitor.get(f"{BASE}/b/<script>")
    assert known.status_code == unknown.status_code == 200
    for sign in drill_templates.TEMPLATES["parcel"].signs:
        assert sign in known.text
    for text in (known.text, unknown.text):
        assert "tatbikat" in text and "<script>" not in text
        for tag in ("<input", "<form", "<textarea", "<button"):
            assert tag not in text
    assert PEOPLE[0] not in known.text and "set-cookie" not in known.headers


def test_only_a_visible_page_counts_as_a_click(app, manager, sent):
    visitor = TestClient(app, base_url=BASE)
    visitor.get(sent[PEOPLE[0]])  # what a mail filter does
    assert result(manager)["clicked"] == 0
    for _ in range(2):
        assert visitor.post(sent[PEOPLE[0]]).status_code == 204
    assert visitor.post(f"{BASE}/b/{'x' * 43}").status_code == 204
    assert result(manager)["clicked"] == 1


def test_own_host_for_links_shows_only_the_page(tmp_path, inbox, dns):
    base = "https://posta.bildirim.example"
    options = {"server": inbox.server, "lookup": dns, "link_base": base, "pause": 0}
    app = panel.create_app(tmp_path / "p.db", ["panel.firma.example"], options, {"deniz", "umut"})
    app.state.store.add_user("deniz", PASSWORD, "analyst")
    app.state.drills.store.set_manager("deniz", True)
    manager = sign_in(app, "deniz")
    prove(manager, dns, "firma.example")
    assert manager.post("/api/panel/drills", json=plan()).status_code == 422  # not proven to be theirs
    prove(manager, dns, "bildirim.example")
    assert manager.post("/api/panel/drills", json=plan()).status_code == 201
    app.state.drills.send_waiting()
    link = link_in(inbox.mails[0][1])
    assert link.startswith("https://posta.bildirim.example/b/")
    outside = TestClient(app, base_url="https://posta.bildirim.example", headers=OWN)
    assert outside.get(link).status_code == outside.get("/static/drill-page.js").status_code == 200
    for path in ("/", "/health", "/static/panel.js", "/api/panel/me", "/api/v1/ping"):
        assert outside.get(path).status_code == 404


# Noticing


def test_report_of_a_drill_counts_and_stays_out_of_the_list(employee, manager, sent):
    answer = employee.post("/api/v1/reports", json=reported(sent[PEOPLE[3]]))
    assert answer.status_code == 201 and answer.json()["drill"] is True
    assert waiting(manager) == 0 and result(manager)["reported"] == 1
    people = {p["address"]: p for p in manager.post("/api/panel/drills/1/people").json()}
    # The secret in the link decides, not the address that the extension states.
    assert people[PEOPLE[3]]["reported_at"] and people[PEOPLE[3]]["note"] == "Kargom yok"
    assert sum(bool(p["reported_at"]) for p in people.values()) == 1


def test_safe_links_wrapper_is_understood(employee, manager, sent):
    from urllib.parse import quote

    link = f"https://eur01.safelinks.protection.outlook.com/?url={quote(sent[PEOPLE[0]], safe='')}&data=x"
    assert employee.post("/api/v1/reports", json=reported(link)).json().get("drill")


@pytest.mark.parametrize(
    "change",
    [
        {"subject": "Acil ödeme"},
        {"from": "patron@kotu.example"},
        {"attachments": ["fatura.exe"]},
        {"body": "Bu numarayı arayın"},
        {"extra_text": " Sorun olursa 0850 000 00 00"},
        {"extra_link": "https://kotu.example/"},
        {"extra_link": "http://[bozuk"},
    ],
)
def test_attack_with_a_copied_link_stays_visible(employee, manager, sent, change):
    sample = reported(sent[PEOPLE[0]])
    if "extra_link" in change:
        sample["email"]["links"].append({"url": change["extra_link"], "text": None})
    elif "extra_text" in change:
        sample["email"]["body"] += change["extra_text"]
    else:
        sample["email"].update(change)
    assert "drill" not in employee.post("/api/v1/reports", json=sample).json()
    assert waiting(manager) == 1
    assert manager.get("/api/panel/reports/1").json()["drill"] == 1


@pytest.mark.parametrize(
    "link", ["https://kotu.example/?u={}", "{}?x=1", "https://kotu.example/b/{token}", "{}#x"]
)
def test_links_that_only_look_like_the_drill_do_not_count(employee, manager, sent, link):
    real = sent[PEOPLE[0]]
    employee.post("/api/v1/reports", json=reported(link.format(real, token=real.rsplit("/", 1)[1])))
    assert waiting(manager) == 1 and result(manager)["reported"] == 0


# Records and deletion


def test_everything_leaves_a_record(manager, sent):
    manager.post("/api/panel/drills/1/people")
    log = result(manager)["log"]
    assert [(e["user"], e["action"]) for e in log] == [("deniz", "names_viewed"), ("deniz", "started")]
    assert [e["action"] for e in manager.get("/api/panel/drills").json()["log"]] == [
        "domain_verified", "domain_added"
    ]  # fmt: skip


def names_on_disk(path):
    files = [path, path.with_name("panel.db-wal")]
    return any(b"kisi1@firma" in f.read_bytes() for f in files if f.exists())


def test_names_disappear_after_a_month_and_totals_stay(app, employee, manager, sent, store_path):
    employee.post("/api/v1/reports", json=reported(sent[PEOPLE[1]]))
    TestClient(app, base_url=BASE).post(sent[PEOPLE[1]])
    before = result(manager)
    app.state.drills.store.purge()
    assert names_on_disk(store_path)
    old = (datetime.now(UTC) - timedelta(days=31)).isoformat(timespec="seconds")
    with sqlite3.connect(store_path) as db:
        db.execute("UPDATE drills SET started_at = ?", (old,))
    app.state.drills.store.purge()
    after = result(manager)
    assert not names_on_disk(store_path) and manager.post("/api/panel/drills/1/people").json() == []
    assert after["names_deleted_at"]
    for total in ("people", "sent", "reported", "clicked", "both"):
        assert after[total] == before[total]
    # The old link still teaches, but leads to nobody.
    assert "tatbikat" in TestClient(app, base_url=BASE).get(sent[PEOPLE[1]]).text


def test_deleting_a_person_covers_drills(app, manager, sent, store_path):
    app.state.store.set_role("deniz", "admin")
    manager.post("/api/panel/reports/delete-reporter", json={"reporter": PEOPLE[1]})
    assert not names_on_disk(store_path)
    assert result(manager)["sent"] == 6 and len(manager.post("/api/panel/drills/1/people").json()) == 5


def test_waiting_mails_expire(app, manager, dns, inbox, store_path):
    prove(manager, dns, "firma.example")
    manager.post("/api/panel/drills", json=plan())
    old = (datetime.now(UTC) - timedelta(hours=25)).isoformat(timespec="seconds")
    with sqlite3.connect(store_path) as db:
        db.execute("UPDATE drills SET started_at = ?", (old,))
    app.state.drills.store.purge()
    app.state.drills.send_waiting()
    assert inbox.mails == [] and result(manager)["not_sent"] == 6


# Settings


def test_mail_settings():
    assert drill_mail.mail_server({}) is None
    given = {"HOST": "mail.firma.example", "USER": "u", "PASSWORD": "p"}
    env = {f"PHISHGUARD_SMTP_{k}": v for k, v in given.items()}
    server = drill_mail.mail_server(env)
    assert (server.port, server.security) == (587, "starttls") and "password" not in repr(server)
    for wrong in ({"SECURITY": "none"}, {"SECURITY": "ssl"}, {"PORT": "x"}):
        with pytest.raises(drill_mail.ConfigError):
            drill_mail.mail_server(env | {f"PHISHGUARD_SMTP_{k}": v for k, v in wrong.items()})
    assert drill_mail.drill_url({"PHISHGUARD_DRILL_URL": "https://a.example/"}) == "https://a.example"
    for wrong in ("http://a.example", "https://a.example/x", "https://u@a.example", "a.example"):
        with pytest.raises(drill_mail.ConfigError):
            drill_mail.drill_url({"PHISHGUARD_DRILL_URL": wrong})


def test_permission_on_the_command_line(tmp_path):
    db = tmp_path / "panel.db"
    store = Store(db)
    assert cli.main(["--db", str(db), "drills", "deniz"]) == 1
    store.add_user("deniz", PASSWORD, "analyst")
    for args, allowed in ((["drills", "Deniz"], True), (["drills", "deniz", "--off"], False)):
        assert cli.main(["--db", str(db), *args]) == 0
        assert DrillStore(store).is_manager("deniz") is allowed


def test_database_of_an_older_panel_is_extended(app, tmp_path):
    old = tmp_path / "old.db"
    Store(old)
    shutil.copy(old, tmp_path / "copy.db")
    assert panel.create_app(tmp_path / "copy.db", ["x"]).state.drills.store.list() == []
