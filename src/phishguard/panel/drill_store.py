"""Storage of phishing drills, in the same database as the rest of the panel."""

from __future__ import annotations

import random
import sqlite3
from datetime import timedelta

from . import security
from .store import Store, _iso, _now

NAME_DAYS = 30  # after this, only totals are left
SEND_HOURS = 24  # what could not be sent by then is given up

_SCHEMA = """
CREATE TABLE IF NOT EXISTS drill_managers (
    user TEXT PRIMARY KEY REFERENCES users (name) ON DELETE CASCADE
);
CREATE TABLE IF NOT EXISTS drill_domains (
    domain TEXT PRIMARY KEY,
    code TEXT NOT NULL,
    verified_at TEXT
);
CREATE TABLE IF NOT EXISTS drills (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    template TEXT NOT NULL,
    sender_domain TEXT NOT NULL,
    link_base TEXT NOT NULL,
    started_by TEXT NOT NULL,
    started_at TEXT NOT NULL,
    stopped_at TEXT,
    problem TEXT,
    names_deleted_at TEXT
);
-- state: waiting, sending, sent, failed, cancelled
CREATE TABLE IF NOT EXISTS drill_people (
    id INTEGER PRIMARY KEY,
    drill INTEGER NOT NULL REFERENCES drills (id),
    address TEXT,
    token TEXT UNIQUE,
    state TEXT NOT NULL DEFAULT 'waiting',
    tries INTEGER NOT NULL DEFAULT 0,
    error TEXT,
    sent_at TEXT,
    clicked_at TEXT,
    reported_at TEXT,
    note TEXT
);
CREATE INDEX IF NOT EXISTS idx_drill_people ON drill_people (drill, state);
CREATE TABLE IF NOT EXISTS drill_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    at TEXT NOT NULL,
    user TEXT NOT NULL,
    action TEXT NOT NULL,
    drill INTEGER,
    detail TEXT NOT NULL DEFAULT ''
);
"""
_TOTALS = """
    COUNT(*) AS people,
    COALESCE(SUM(state IN ('waiting', 'sending')), 0) AS waiting,
    COALESCE(SUM(state = 'sent'), 0) AS sent,
    COALESCE(SUM(state IN ('failed', 'cancelled')), 0) AS not_sent,
    COALESCE(SUM(state = 'sent' AND reported_at IS NOT NULL), 0) AS reported,
    COALESCE(SUM(state = 'sent' AND clicked_at IS NOT NULL), 0) AS clicked,
    COALESCE(SUM(state = 'sent' AND reported_at IS NOT NULL AND clicked_at IS NOT NULL), 0) AS both,
    CAST(MIN((julianday(reported_at) - julianday(sent_at)) * 1440) AS INTEGER) AS first_report_minutes
"""


class DrillStore:
    def __init__(self, store: Store) -> None:
        self._connect = store._connect
        self._empty_log = store._empty_log
        with self._connect() as db:
            db.executescript(_SCHEMA)
            # The panel stopped in the middle of these. They may have arrived, so they are not repeated.
            db.execute(
                "UPDATE drill_people SET state = 'failed', error = 'Panel gönderim sırasında kapandı.'"
                " WHERE state = 'sending'"
            )

    # Who may run drills, and the record of what they did

    def set_manager(self, user: str, allowed: bool) -> None:
        with self._connect() as db:
            if allowed:
                db.execute("INSERT OR IGNORE INTO drill_managers VALUES (?)", (user,))
            else:
                db.execute("DELETE FROM drill_managers WHERE user = ?", (user,))

    def is_manager(self, user: str) -> bool:
        with self._connect() as db:
            return bool(
                db.execute(
                    "SELECT 1 FROM drill_managers JOIN users ON name = user"
                    " WHERE user = ? AND role != 'viewer'",
                    (user,),
                ).fetchone()
            )

    def managers(self) -> set[str]:
        with self._connect() as db:
            rows = db.execute(
                "SELECT user FROM drill_managers JOIN users ON name = user WHERE role != 'viewer'"
            )
            return {r["user"] for r in rows}

    @staticmethod
    def _note(db: sqlite3.Connection, user: str, action: str, drill: int | None = None, detail="") -> None:
        db.execute(
            "INSERT INTO drill_log (at, user, action, drill, detail) VALUES (?, ?, ?, ?, ?)",
            (_iso(_now()), user, action, drill, detail),
        )

    def note(self, user: str, action: str, drill: int | None = None, detail: str = "") -> None:
        with self._connect() as db:
            self._note(db, user, action, drill, detail)

    def log(self, drill: int | None = None) -> list[dict]:
        """The record of one drill, or of domains and test emails."""
        with self._connect() as db:
            rows = db.execute(
                "SELECT at, user, action, detail FROM drill_log WHERE drill IS ? ORDER BY id DESC LIMIT 50",
                (drill,),
            ).fetchall()
        return [dict(r) for r in rows]

    # Domains

    def domains(self) -> list[dict]:
        with self._connect() as db:
            return [dict(r) for r in db.execute("SELECT * FROM drill_domains ORDER BY domain")]

    def add_domain(self, domain: str, user: str) -> None:
        with self._connect() as db:
            code = "phishguard-site=" + security.new_token()
            if db.execute(
                "INSERT OR IGNORE INTO drill_domains (domain, code) VALUES (?, ?)", (domain, code)
            ).rowcount:
                self._note(db, user, "domain_added", detail=domain)

    def set_verified(self, domain: str, verified: bool, user: str) -> None:
        with self._connect() as db:
            changed = db.execute(
                "UPDATE drill_domains SET verified_at = ? WHERE domain = ? AND (verified_at IS NULL) = ?",
                (_iso(_now()) if verified else None, domain, verified),
            ).rowcount
            if changed:
                self._note(db, user, "domain_verified" if verified else "domain_lost", detail=domain)

    def remove_domain(self, domain: str, user: str) -> bool:
        with self._connect() as db:
            removed = db.execute("DELETE FROM drill_domains WHERE domain = ?", (domain,)).rowcount > 0
            if removed:
                self._note(db, user, "domain_removed", detail=domain)
        return removed

    # Drills

    def create(self, drill: dict, addresses: list[str], user: str) -> int:
        # The order of the rows must not reveal who is who after the addresses are deleted.
        addresses = random.SystemRandom().sample(addresses, len(addresses))
        columns = ("name", "template", "sender_domain", "link_base")
        with self._connect() as db:
            number = db.execute(
                "INSERT INTO drills (name, template, sender_domain, link_base, started_by, started_at)"
                " VALUES (?, ?, ?, ?, ?, ?)",
                (*(drill[c] for c in columns), user, _iso(_now())),
            ).lastrowid
            db.executemany(
                "INSERT INTO drill_people (drill, address) VALUES (?, ?)", [(number, a) for a in addresses]
            )
            self._note(db, user, "started", number, f"{len(addresses)} alıcı")
        return number

    def people_since(self, hours: int) -> int:
        with self._connect() as db:
            return db.execute(
                "SELECT COUNT(*) FROM drill_people JOIN drills ON drills.id = drill WHERE started_at > ?",
                (_iso(_now() - timedelta(hours=hours)),),
            ).fetchone()[0]

    def list(self) -> list[dict]:
        with self._connect() as db:
            rows = db.execute(
                f"SELECT d.*, t.* FROM drills AS d JOIN"
                f" (SELECT drill, {_TOTALS} FROM drill_people GROUP BY drill) AS t"
                " ON t.drill = d.id ORDER BY d.id DESC LIMIT 200"
            ).fetchall()
        return [self._shape(r) for r in rows]

    def get(self, number: int) -> dict | None:
        with self._connect() as db:
            row = db.execute(
                f"SELECT d.*, t.* FROM drills AS d, (SELECT {_TOTALS} FROM drill_people WHERE drill = ?) AS t"
                " WHERE d.id = ?",
                (number, number),
            ).fetchone()
        return self._shape(row) if row else None

    @staticmethod
    def _shape(row: sqlite3.Row) -> dict:
        item = dict(row)
        item.pop("drill", None)
        item["state"] = "stopped" if item["stopped_at"] else "sending" if item["waiting"] else "sent"
        return item

    def people(self, number: int, user: str) -> list[dict]:
        """Results by person. Every look at them is recorded."""
        with self._connect() as db:
            rows = db.execute(
                "SELECT address, state, error, sent_at, clicked_at, reported_at, note FROM drill_people"
                " WHERE drill = ? AND address IS NOT NULL ORDER BY address",
                (number,),
            ).fetchall()
            self._note(db, user, "names_viewed", number)
        return [dict(r) for r in rows]

    def stop(self, number: int, user: str) -> bool:
        with self._connect() as db:
            stopped = db.execute(
                "UPDATE drills SET stopped_at = ? WHERE id = ? AND stopped_at IS NULL AND EXISTS"
                " (SELECT 1 FROM drill_people WHERE drill = drills.id AND state = 'waiting')",
                (_iso(_now()), number),
            ).rowcount
            if stopped:
                db.execute(
                    "UPDATE drill_people SET state = 'cancelled' WHERE drill = ? AND state = 'waiting'",
                    (number,),
                )
                self._note(db, user, "stopped", number)
        return stopped > 0

    # Deleting names

    @staticmethod
    def _forget(db: sqlite3.Connection, where: str, params: tuple) -> int:
        """The rows stay for the totals, without anything that leads to a person."""
        return db.execute(
            "UPDATE drill_people SET address = NULL, token = NULL, error = NULL, note = NULL,"
            f" state = CASE state WHEN 'waiting' THEN 'cancelled' ELSE state END WHERE {where}",
            params,
        ).rowcount

    def forget_names(self, number: int, user: str) -> bool:
        with self._connect() as db:
            done = db.execute(
                "UPDATE drills SET names_deleted_at = ? WHERE id = ? AND names_deleted_at IS NULL",
                (_iso(_now()), number),
            ).rowcount
            if done:
                self._forget(db, "drill = ?", (number,))
                self._note(db, user, "names_deleted", number)
        self._empty_log()
        return done > 0

    def forget_address(self, address: str) -> None:
        with self._connect() as db:
            self._forget(db, "address = ?", (address,))
        self._empty_log()

    def purge(self) -> None:
        late = _iso(_now() - timedelta(hours=SEND_HOURS))
        with self._connect() as db:
            db.execute(
                "UPDATE drill_people SET state = 'failed', error = 'Bir gün içinde gönderilemedi.'"
                " WHERE state = 'waiting' AND drill IN (SELECT id FROM drills WHERE started_at < ?)",
                (late,),
            )
            old = db.execute(
                "SELECT id FROM drills WHERE names_deleted_at IS NULL AND started_at < ?",
                (_iso(_now() - timedelta(days=NAME_DAYS)),),
            ).fetchall()
        for row in old:
            self.forget_names(row["id"], "PhishGuard")

    # Sending

    def has_waiting(self) -> bool:
        with self._connect() as db:
            return bool(db.execute("SELECT 1 FROM drill_people WHERE state = 'waiting' LIMIT 1").fetchone())

    def claim(self) -> dict | None:
        """Take the next recipient. From here on nobody else sends to them, not even after a restart."""
        token = security.new_token()
        with self._connect() as db:
            row = db.execute(
                "UPDATE drill_people SET state = 'sending', token = ?, tries = tries + 1 WHERE id ="
                " (SELECT id FROM drill_people WHERE state = 'waiting' ORDER BY tries, id LIMIT 1)"
                " RETURNING id, drill, address",
                (security.digest(token),),
            ).fetchone()
            if row is None:
                return None
            drill = db.execute("SELECT * FROM drills WHERE id = ?", (row["drill"],)).fetchone()
        return dict(row) | {"token": token, "plan": dict(drill)}

    def finish(self, person: int, state: str, error: str | None = None) -> None:
        sent = _iso(_now()) if state == "sent" else None
        with self._connect() as db:
            db.execute(
                "UPDATE drill_people SET state = ?, error = ?, sent_at = ?"
                " WHERE id = ? AND state = 'sending'",
                (state, error, sent, person),
            )
            # Stopped or anonymised while this one was on its way.
            db.execute(
                "UPDATE drill_people SET state = 'cancelled' WHERE id = ? AND state = 'waiting'"
                " AND (address IS NULL OR drill IN (SELECT id FROM drills WHERE stopped_at IS NOT NULL))",
                (person,),
            )

    def set_problem(self, problem: str | None) -> None:
        """Shown with the drills that are still being sent."""
        with self._connect() as db:
            db.execute(
                "UPDATE drills SET problem = ? WHERE problem IS NOT ? AND (? IS NULL OR id IN"
                " (SELECT drill FROM drill_people WHERE state = 'waiting'))",
                (problem, problem, problem),
            )

    # What recipients do. The token is known only to the one who got the email.

    def find(self, token: str) -> dict | None:
        with self._connect() as db:
            row = db.execute(
                "SELECT p.id AS person, d.id AS drill, d.template, d.sender_domain, d.link_base"
                " FROM drill_people AS p JOIN drills AS d ON d.id = p.drill WHERE p.token = ?",
                (security.digest(token),),
            ).fetchone()
        return dict(row) if row else None

    # Only the first time is remembered.

    def clicked(self, person: int) -> None:
        with self._connect() as db:
            db.execute(
                "UPDATE drill_people SET clicked_at = ? WHERE id = ? AND clicked_at IS NULL",
                (_iso(_now()), person),
            )

    def reported(self, person: int, note: str) -> None:
        with self._connect() as db:
            db.execute(
                "UPDATE drill_people SET reported_at = ?, note = ? WHERE id = ? AND reported_at IS NULL",
                (_iso(_now()), note, person),
            )
