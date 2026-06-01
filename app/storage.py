"""SQLite-backed storage layer.

Kept deliberately thin and synchronous: SQLite is fast enough for this
workload and a single module makes the data access easy to read and test.
Pass ``":memory:"`` as the path for an isolated database (used in tests).
"""

from __future__ import annotations

import sqlite3
import threading
from dataclasses import dataclass
from datetime import datetime, timezone

SCHEMA = """
CREATE TABLE IF NOT EXISTS links (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    target      TEXT    NOT NULL,
    created_at  TEXT    NOT NULL,
    clicks      INTEGER NOT NULL DEFAULT 0
);
CREATE TABLE IF NOT EXISTS visits (
    id        INTEGER PRIMARY KEY AUTOINCREMENT,
    link_id   INTEGER NOT NULL REFERENCES links(id),
    visited_at TEXT   NOT NULL,
    referrer  TEXT,
    user_agent TEXT
);
CREATE INDEX IF NOT EXISTS idx_visits_link ON visits(link_id);
"""


@dataclass(frozen=True)
class Link:
    id: int
    target: str
    created_at: str
    clicks: int


def _now() -> str:
    return datetime.now(timezone.utc).isoformat()


class Storage:
    def __init__(self, path: str = "shrink.db") -> None:
        # check_same_thread=False + a lock lets the single connection be shared
        # across FastAPI's threadpool workers safely.
        self._conn = sqlite3.connect(path, check_same_thread=False)
        self._conn.row_factory = sqlite3.Row
        self._lock = threading.Lock()
        with self._lock:
            self._conn.executescript(SCHEMA)

    def create_link(self, target: str) -> Link:
        with self._lock:
            cur = self._conn.execute(
                "INSERT INTO links (target, created_at) VALUES (?, ?)",
                (target, _now()),
            )
            self._conn.commit()
            row = self._conn.execute(
                "SELECT * FROM links WHERE id = ?", (cur.lastrowid,)
            ).fetchone()
        return _to_link(row)

    def get_link(self, link_id: int) -> Link | None:
        with self._lock:
            row = self._conn.execute(
                "SELECT * FROM links WHERE id = ?", (link_id,)
            ).fetchone()
        return _to_link(row) if row else None

    def record_visit(
        self, link_id: int, referrer: str | None, user_agent: str | None
    ) -> None:
        with self._lock:
            self._conn.execute(
                "INSERT INTO visits (link_id, visited_at, referrer, user_agent) "
                "VALUES (?, ?, ?, ?)",
                (link_id, _now(), referrer, user_agent),
            )
            self._conn.execute(
                "UPDATE links SET clicks = clicks + 1 WHERE id = ?", (link_id,)
            )
            self._conn.commit()

    def recent_visits(self, link_id: int, limit: int = 20) -> list[dict]:
        with self._lock:
            rows = self._conn.execute(
                "SELECT visited_at, referrer, user_agent FROM visits "
                "WHERE link_id = ? ORDER BY id DESC LIMIT ?",
                (link_id, limit),
            ).fetchall()
        return [dict(row) for row in rows]

    def close(self) -> None:
        self._conn.close()


def _to_link(row: sqlite3.Row) -> Link:
    return Link(
        id=row["id"],
        target=row["target"],
        created_at=row["created_at"],
        clicks=row["clicks"],
    )
