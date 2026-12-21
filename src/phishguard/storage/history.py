"""SQLite history of analyses."""

from __future__ import annotations

import json
import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from datetime import UTC, datetime
from pathlib import Path

_SCHEMA = """
CREATE TABLE IF NOT EXISTS analyses (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    created_at TEXT NOT NULL,
    source TEXT NOT NULL,
    subject TEXT NOT NULL,
    sender TEXT NOT NULL,
    score REAL,
    category TEXT NOT NULL,
    result TEXT NOT NULL
);
CREATE INDEX IF NOT EXISTS idx_analyses_category ON analyses (category, id);
"""
_COLUMNS = "id, created_at, source, subject, sender, score, category"


class History:
    def __init__(self, path: Path) -> None:
        self.path = path
        path.parent.mkdir(parents=True, exist_ok=True)
        with self._connect() as db:
            db.executescript(_SCHEMA)

    @contextmanager
    def _connect(self) -> Iterator[sqlite3.Connection]:
        db = sqlite3.connect(self.path, timeout=10)
        db.row_factory = sqlite3.Row
        try:
            with db:  # commit on success, roll back on error
                yield db
        finally:
            db.close()

    def add(self, result: dict, source: str) -> tuple[int, str]:
        created = datetime.now(UTC).isoformat(timespec="seconds")
        with self._connect() as db:
            cursor = db.execute(
                "INSERT INTO analyses (created_at, source, subject, sender, score, category, result)"
                " VALUES (?, ?, ?, ?, ?, ?, ?)",
                (
                    created,
                    source,
                    result["email"]["subject"][:300],
                    result["email"]["from"][:300],
                    result["score"],
                    result["category"],
                    json.dumps(result, ensure_ascii=False),
                ),
            )
            return int(cursor.lastrowid), created

    def list(
        self, limit: int = 20, offset: int = 0, category: str | None = None, query: str | None = None
    ) -> dict:
        where, params = [], []
        if category:
            where.append("category = ?")
            params.append(category)
        if query:
            escaped = query.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
            where.append("(subject LIKE ? ESCAPE '\\' OR sender LIKE ? ESCAPE '\\')")
            params += [f"%{escaped}%"] * 2
        clause = f" WHERE {' AND '.join(where)}" if where else ""
        with self._connect() as db:
            total = db.execute(f"SELECT COUNT(*) FROM analyses{clause}", params).fetchone()[0]
            rows = db.execute(
                f"SELECT {_COLUMNS} FROM analyses{clause} ORDER BY id DESC LIMIT ? OFFSET ?",
                [*params, limit, offset],
            ).fetchall()
        return {"total": total, "items": [dict(r) for r in rows]}

    def get(self, analysis_id: int) -> dict | None:
        with self._connect() as db:
            row = db.execute("SELECT * FROM analyses WHERE id = ?", (analysis_id,)).fetchone()
        if row is None:
            return None
        return json.loads(row["result"]) | {
            "id": row["id"],
            "created_at": row["created_at"],
            "source": row["source"],
        }

    def delete(self, analysis_id: int) -> bool:
        with self._connect() as db:
            return db.execute("DELETE FROM analyses WHERE id = ?", (analysis_id,)).rowcount > 0

    def stats(self) -> dict[str, int]:
        with self._connect() as db:
            rows = db.execute("SELECT category, COUNT(*) FROM analyses GROUP BY category").fetchall()
        return {r[0]: r[1] for r in rows}
