"""SQLite storage of the IT panel."""

from __future__ import annotations

import hashlib
import json
import sqlite3
from collections import Counter
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import UTC, date, datetime, timedelta
from email.utils import parseaddr
from pathlib import Path

from . import security, two_step

STATUSES = ("new", "malicious", "harmless")
DEFAULT_REPORT_DAYS = 90
COUNT_DAYS = 400
SESSION_HOURS = 12
SIGN_IN_MINUTES = 10  # for the steps after the password
TEMPORARY_DAYS = 7
LOG_DAYS = 365
# viewer: looks. analyst: also decides on reports. admin: also deletes, users, keys, settings.
ROLES = ("viewer", "analyst", "admin")

_SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    name TEXT PRIMARY KEY,
    password TEXT NOT NULL,
    role TEXT NOT NULL DEFAULT 'viewer',
    temporary_until TEXT,  -- set while the password is one that an administrator handed out
    totp TEXT,
    totp_step INTEGER NOT NULL DEFAULT 0,  -- the last code used, so that none works twice
    last_login TEXT
);
-- verified: the code of the authenticator app was given. new_totp: a setup that is not confirmed yet.
CREATE TABLE IF NOT EXISTS sessions (
    token TEXT PRIMARY KEY,
    user TEXT NOT NULL REFERENCES users (name) ON DELETE CASCADE,
    expires_at TEXT NOT NULL,
    verified INTEGER NOT NULL,
    new_totp TEXT
);
CREATE TABLE IF NOT EXISTS panel_log (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    at TEXT NOT NULL,
    user TEXT NOT NULL,
    action TEXT NOT NULL,
    detail TEXT NOT NULL DEFAULT ''
);
CREATE TABLE IF NOT EXISTS keys (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    label TEXT NOT NULL,
    token TEXT NOT NULL UNIQUE,
    created_at TEXT NOT NULL,
    last_used TEXT
);
CREATE TABLE IF NOT EXISTS settings (name TEXT PRIMARY KEY, value TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS reports (
    number INTEGER PRIMARY KEY AUTOINCREMENT,
    id TEXT NOT NULL UNIQUE,
    received_at TEXT NOT NULL,
    reporter TEXT NOT NULL,
    sender TEXT NOT NULL,
    subject TEXT NOT NULL,
    score REAL,
    category TEXT,
    same_mail TEXT NOT NULL,
    status TEXT NOT NULL DEFAULT 'new',
    handled_by TEXT,
    handled_at TEXT,
    data TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_reports_same ON reports (same_mail);
CREATE INDEX IF NOT EXISTS idx_reports_received ON reports (received_at);
CREATE TABLE IF NOT EXISTS counts (
    day TEXT NOT NULL,
    batch TEXT NOT NULL,
    checked INTEGER NOT NULL,
    phishing INTEGER NOT NULL,
    suspicious INTEGER NOT NULL,
    unknown INTEGER NOT NULL,
    false_alarms INTEGER NOT NULL,
    methods TEXT NOT NULL,
    PRIMARY KEY (day, batch)
);
"""
_COLUMNS = "number, received_at, reporter, sender, subject, score, category, status, handled_by, handled_at"
_NUMBERS = ("checked", "phishing", "suspicious", "unknown", "false_alarms")


class LastAdmin(Exception):
    """Without an administrator nobody could manage the panel any more."""


def _now() -> datetime:
    return datetime.now(UTC)


def _iso(moment: datetime) -> str:
    return moment.isoformat(timespec="seconds")


def _same_mail(sender: str, subject: str) -> str:
    """Equal for copies of one email that several employees received."""
    address = parseaddr(sender)[1] or sender
    text = f"{address.strip().casefold()}\n{' '.join(subject.split()).casefold()}"
    return hashlib.sha256(text.encode()).hexdigest()


class Store:
    def __init__(self, path: Path) -> None:
        self.path = path
        path.parent.mkdir(parents=True, exist_ok=True)
        path.touch(mode=0o600)
        with self._connect() as db:
            db.execute("PRAGMA journal_mode = WAL")
            self._upgrade(db)
            db.executescript(_SCHEMA)

    @staticmethod
    def _upgrade(db: sqlite3.Connection) -> None:
        """From the version without roles, where everybody had all rights and keeps them."""
        db.execute("BEGIN IMMEDIATE")
        columns = {row["name"] for row in db.execute("PRAGMA table_info(users)")}
        if columns and "role" not in columns:
            for column in (
                "role TEXT NOT NULL DEFAULT 'viewer'",
                "temporary_until TEXT",
                "totp TEXT",
                "totp_step INTEGER NOT NULL DEFAULT 0",
                "last_login TEXT",
            ):
                db.execute(f"ALTER TABLE users ADD COLUMN {column}")
            db.execute("UPDATE users SET role = 'admin'")
            db.execute("DROP TABLE sessions")  # everybody signs in again
        db.commit()

    @contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        db = sqlite3.connect(self.path, timeout=10)
        db.row_factory = sqlite3.Row
        db.execute("PRAGMA foreign_keys = ON")
        db.execute("PRAGMA secure_delete = ON")  # deleted mail is overwritten, not only unlinked
        try:
            with db:
                yield db
        finally:
            db.close()

    # Users

    def add_user(self, name: str, password: str, role: str, temporary: bool = False) -> bool:
        """False when the name is taken."""
        hashed, until = security.hash_password(password), self._until(temporary)
        with self._connect() as db:
            return (
                db.execute(
                    "INSERT OR IGNORE INTO users (name, password, role, temporary_until) VALUES (?, ?, ?, ?)",
                    (name, hashed, role, until),
                ).rowcount
                > 0
            )

    @staticmethod
    def _until(temporary: bool) -> str | None:
        return _iso(_now() + timedelta(days=TEMPORARY_DAYS)) if temporary else None

    def set_password(self, name: str, password: str, temporary: bool = False) -> bool:
        """Also ends that user's sessions."""
        hashed = security.hash_password(password)
        with self._connect() as db:
            changed = db.execute(
                "UPDATE users SET password = ?, temporary_until = ? WHERE name = ?",
                (hashed, self._until(temporary), name),
            ).rowcount
            db.execute("DELETE FROM sessions WHERE user = ?", (name,))
        return changed > 0

    def user(self, name: str) -> dict | None:
        with self._connect() as db:
            row = db.execute("SELECT * FROM users WHERE name = ?", (name,)).fetchone()
        return dict(row) if row else None

    def users(self) -> list[dict]:
        """For the list in the panel, so without passwords and secrets."""
        with self._connect() as db:
            rows = db.execute(
                "SELECT name, role, last_login, temporary_until, totp IS NOT NULL AS two_step"
                " FROM users ORDER BY name"
            ).fetchall()
        now = _iso(_now())
        return [
            {
                "name": r["name"],
                "role": r["role"],
                "last_login": r["last_login"],
                "two_step": bool(r["two_step"]),
                "password": "own"
                if r["temporary_until"] is None
                else "temporary"
                if r["temporary_until"] > now
                else "expired",
            }
            for r in rows
        ]

    @staticmethod
    def _keep_an_admin(db: sqlite3.Connection) -> None:
        # Runs after the change and in its transaction. The error undoes the change.
        if not db.execute("SELECT 1 FROM users WHERE role = 'admin'").fetchone():
            raise LastAdmin

    def set_role(self, name: str, role: str) -> bool:
        with self._connect() as db:
            changed = db.execute("UPDATE users SET role = ? WHERE name = ?", (role, name)).rowcount
            if changed:
                self._keep_an_admin(db)
        return changed > 0

    def remove_user(self, name: str, force: bool = False) -> bool:
        with self._connect() as db:
            removed = db.execute("DELETE FROM users WHERE name = ?", (name,)).rowcount
            if removed and not force:
                self._keep_an_admin(db)
        return removed > 0

    # Two-step sign-in

    def set_two_step(self, name: str, secret: str | None, step: int = 0) -> bool:
        """Also ends that user's sessions."""
        with self._connect() as db:
            changed = db.execute(
                "UPDATE users SET totp = ?, totp_step = ? WHERE name = ?", (secret, step, name)
            ).rowcount
            db.execute("DELETE FROM sessions WHERE user = ?", (name,))
        return changed > 0

    def use_code(self, name: str, code: str) -> bool:
        """Every code works once, also when two requests bring it at the same moment."""
        user = self.user(name)
        if user is None or user["totp"] is None:
            return False
        step = two_step.matching_step(user["totp"], code, user["totp_step"])
        if step is None:
            return False
        with self._connect() as db:
            return (
                db.execute(
                    "UPDATE users SET totp_step = ? WHERE name = ? AND totp = ? AND totp_step < ?",
                    (step, name, user["totp"], step),
                ).rowcount
                > 0
            )

    # Sessions

    def start_session(self, user: str, verified: bool, complete: bool) -> str:
        """complete: signed in. Otherwise steps are missing and there is little time for them."""
        token = security.new_token()
        length = timedelta(hours=SESSION_HOURS) if complete else timedelta(minutes=SIGN_IN_MINUTES)
        with self._connect() as db:
            db.execute(
                "INSERT INTO sessions (token, user, expires_at, verified) VALUES (?, ?, ?, ?)",
                (security.digest(token), user, _iso(_now() + length), verified),
            )
            if complete:
                db.execute("UPDATE users SET last_login = ? WHERE name = ?", (_iso(_now()), user))
        return token

    def session(self, token: str) -> dict | None:
        """The user of a session together with how far the sign-in is."""
        with self._connect() as db:
            row = db.execute(
                "SELECT users.*, verified, new_totp FROM sessions JOIN users ON name = user"
                " WHERE token = ? AND expires_at > ?",
                (security.digest(token), _iso(_now())),
            ).fetchone()
        return dict(row) if row else None

    def offer_two_step(self, token: str, secret: str) -> None:
        with self._connect() as db:
            db.execute("UPDATE sessions SET new_totp = ? WHERE token = ?", (secret, security.digest(token)))

    def end_session(self, token: str) -> None:
        with self._connect() as db:
            db.execute("DELETE FROM sessions WHERE token = ?", (security.digest(token),))

    # Record of who managed what

    def note(self, user: str, action: str, detail: str = "") -> None:
        with self._connect() as db:
            db.execute(
                "INSERT INTO panel_log (at, user, action, detail) VALUES (?, ?, ?, ?)",
                (_iso(_now()), user, action, detail),
            )

    def log(self) -> list[dict]:
        with self._connect() as db:
            rows = db.execute("SELECT at, user, action, detail FROM panel_log ORDER BY id DESC LIMIT 100")
            return [dict(r) for r in rows]

    # Keys that let the extension send

    def add_key(self, label: str) -> str:
        """The key itself is returned once and never stored."""
        token = security.new_token("pg_")
        with self._connect() as db:
            db.execute(
                "INSERT INTO keys (label, token, created_at) VALUES (?, ?, ?)",
                (label, security.digest(token), _iso(_now())),
            )
        return token

    def keys(self) -> list[dict]:
        with self._connect() as db:
            rows = db.execute("SELECT id, label, created_at, last_used FROM keys ORDER BY id").fetchall()
        return [dict(r) for r in rows]

    def remove_key(self, key_id: int) -> bool:
        with self._connect() as db:
            return db.execute("DELETE FROM keys WHERE id = ?", (key_id,)).rowcount > 0

    def use_key(self, token: str) -> bool:
        now, hashed = _now(), security.digest(token)
        with self._connect() as db:
            row = db.execute("SELECT id, last_used FROM keys WHERE token = ?", (hashed,)).fetchone()
            if row is None:
                return False
            # Once an hour is enough to see that a key is in use.
            if row["last_used"] is None or row["last_used"] < _iso(now - timedelta(hours=1)):
                db.execute("UPDATE keys SET last_used = ? WHERE id = ?", (_iso(now), row["id"]))
        return True

    # Settings

    def report_days(self) -> int:
        with self._connect() as db:
            row = db.execute("SELECT value FROM settings WHERE name = 'report_days'").fetchone()
        return int(row["value"]) if row else DEFAULT_REPORT_DAYS

    def set_report_days(self, days: int) -> None:
        with self._connect() as db:
            db.execute("INSERT OR REPLACE INTO settings VALUES ('report_days', ?)", (str(days),))

    def purge(self) -> None:
        """Delete what is older than the company wants to keep."""
        reports = _iso(_now() - timedelta(days=self.report_days()))
        counts = (_now().date() - timedelta(days=COUNT_DAYS)).isoformat()
        with self._connect() as db:
            db.execute("DELETE FROM reports WHERE received_at < ?", (reports,))
            db.execute("DELETE FROM counts WHERE day < ?", (counts,))
            db.execute("DELETE FROM sessions WHERE expires_at <= ?", (_iso(_now()),))
            db.execute("DELETE FROM panel_log WHERE at < ?", (_iso(_now() - timedelta(days=LOG_DAYS)),))
        # The write-ahead log still holds the deleted text until it is emptied.
        self._empty_log()

    def _empty_log(self) -> None:
        db = sqlite3.connect(self.path, timeout=10)
        try:
            db.execute("PRAGMA wal_checkpoint(TRUNCATE)")
        finally:
            db.close()

    # Reports

    def add_report(self, report: dict) -> tuple[str, bool]:
        """Return when the report arrived and whether it is a new one."""
        email, result = report["email"], report["assessment"] or {}
        received = _iso(_now())
        with self._connect() as db:
            added = db.execute(
                "INSERT INTO reports (id, received_at, reporter, sender, subject, score, category, same_mail,"
                " data) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?) ON CONFLICT (id) DO NOTHING",
                (
                    report["id"],
                    received,
                    report["reporter"],
                    email["from"],
                    email["subject"],
                    result.get("score"),
                    result.get("category"),
                    _same_mail(email["from"], email["subject"]),
                    json.dumps(report, ensure_ascii=False),
                ),
            ).rowcount
            row = db.execute("SELECT received_at FROM reports WHERE id = ?", (report["id"],)).fetchone()
        return row["received_at"], added > 0

    def reports_since(self, hours: int) -> int:
        with self._connect() as db:
            since = _iso(_now() - timedelta(hours=hours))
            return db.execute("SELECT COUNT(*) FROM reports WHERE received_at > ?", (since,)).fetchone()[0]

    def list_reports(self, status: str | None, query: str, limit: int, offset: int) -> dict:
        where, params = [], []
        if status:
            where.append("status = ?")
            params.append(status)
        if query:
            escaped = query.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
            fields = (f"{c} LIKE ? ESCAPE '\\'" for c in ("subject", "sender", "reporter"))
            where.append(f"({' OR '.join(fields)})")
            params += [f"%{escaped}%"] * 3
        clause = f" WHERE {' AND '.join(where)}" if where else ""
        with self._connect() as db:
            total = db.execute(f"SELECT COUNT(*) FROM reports{clause}", params).fetchone()[0]
            rows = db.execute(
                f"SELECT {_COLUMNS}, (SELECT COUNT(*) FROM reports AS other"
                f" WHERE other.same_mail = reports.same_mail) AS copies"
                f" FROM reports{clause} ORDER BY number DESC LIMIT ? OFFSET ?",
                [*params, limit, offset],
            ).fetchall()
            waiting = db.execute("SELECT COUNT(*) FROM reports WHERE status = 'new'").fetchone()[0]
        return {"total": total, "waiting": waiting, "items": [dict(r) for r in rows]}

    def get_report(self, number: int) -> dict | None:
        with self._connect() as db:
            row = db.execute("SELECT * FROM reports WHERE number = ?", (number,)).fetchone()
            if row is None:
                return None
            others = db.execute(
                "SELECT number, received_at, reporter, status FROM reports"
                " WHERE same_mail = ? AND number != ? ORDER BY number DESC LIMIT 200",
                (row["same_mail"], number),
            ).fetchall()
        return json.loads(row["data"]) | {
            "number": number,
            "received_at": row["received_at"],
            "status": row["status"],
            "handled_by": row["handled_by"],
            "handled_at": row["handled_at"],
            "others": [dict(r) for r in others],
        }

    def set_status(self, number: int, status: str, user: str, copies: bool) -> bool:
        column = "same_mail = (SELECT same_mail FROM reports WHERE number = ?)" if copies else "number = ?"
        by, at = (None, None) if status == "new" else (user, _iso(_now()))
        with self._connect() as db:
            return (
                db.execute(
                    f"UPDATE reports SET status = ?, handled_by = ?, handled_at = ? WHERE {column}",
                    (status, by, at, number),
                ).rowcount
                > 0
            )

    def delete_report(self, number: int) -> bool:
        with self._connect() as db:
            deleted = db.execute("DELETE FROM reports WHERE number = ?", (number,)).rowcount
        self._empty_log()
        return deleted > 0

    def delete_reporter(self, reporter: str) -> int:
        with self._connect() as db:
            deleted = db.execute("DELETE FROM reports WHERE reporter = ?", (reporter,)).rowcount
        self._empty_log()
        return deleted

    # Counts

    def add_counts(self, days: list[dict], max_batches: int = 20_000) -> int:
        """Each entry replaces the earlier one of the same day and batch."""
        stored = 0
        with self._connect() as db:
            for entry in days:
                key = (entry["day"], entry["batch"])
                known = db.execute("SELECT 1 FROM counts WHERE day = ? AND batch = ?", key).fetchone()
                if not known:
                    count = db.execute("SELECT COUNT(*) FROM counts WHERE day = ?", key[:1]).fetchone()[0]
                    if count >= max_batches:
                        continue
                db.execute(
                    "INSERT OR REPLACE INTO counts VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                    (*key, *(entry[n] for n in _NUMBERS), json.dumps(entry["methods"])),
                )
                stored += 1
        return stored

    def summary(self, days: int, today: date | None = None) -> dict:
        """Company-wide totals. Single batches never leave this function."""
        today = today or datetime.now().date()
        start, before = today - timedelta(days=days - 1), today - timedelta(days=2 * days - 1)
        sums = ", ".join(f"SUM({n}) AS {n}" for n in _NUMBERS)
        with self._connect() as db:
            rows = db.execute(
                f"SELECT day, COUNT(*) AS browsers, {sums} FROM counts"
                " WHERE day BETWEEN ? AND ? GROUP BY day",
                (before.isoformat(), today.isoformat()),
            ).fetchall()
            methods: Counter[str] = Counter()
            for row in db.execute(
                "SELECT methods FROM counts WHERE day BETWEEN ? AND ?", (start.isoformat(), today.isoformat())
            ):
                methods.update(json.loads(row["methods"]))
            # received_at is UTC, the day boundaries are those of the server's time zone.
            midnight = datetime.combine(start, datetime.min.time()).astimezone(UTC)
            reports = db.execute(
                "SELECT status, COUNT(*) AS n FROM reports WHERE received_at >= ? GROUP BY status",
                (_iso(midnight),),
            ).fetchall()
            missed = db.execute(
                "SELECT COUNT(*) FROM reports WHERE received_at >= ? AND status = 'malicious'"
                " AND category = 'Legitimate'",
                (_iso(midnight),),
            ).fetchone()[0]
        by_day = {r["day"]: dict(r) for r in rows}
        empty = dict.fromkeys(("browsers", *_NUMBERS), 0)
        series = []
        for i in range(days):
            day = (start + timedelta(days=i)).isoformat()
            series.append({**empty, "day": day, **by_day.get(day, {})})

        def total(entries: list[dict]) -> dict[str, int]:
            return {n: sum(e[n] for e in entries) for n in _NUMBERS}

        return {
            "days": series,
            "total": total(series),
            "previous": total([r for d, r in by_day.items() if d < start.isoformat()]),
            "browsers": max(e["browsers"] for e in series),
            "methods": [{"code": c, "count": n} for c, n in methods.most_common(10)],
            "reports": dict.fromkeys(STATUSES, 0) | {r["status"]: r["n"] for r in reports},
            "missed": missed,
        }
