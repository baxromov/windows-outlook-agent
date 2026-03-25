"""SQLite store for persisting email categories across sessions."""

from __future__ import annotations

import sqlite3
import threading
from pathlib import Path

_DB_DIR = Path.home() / ".outlook-agent"
_DB_PATH = _DB_DIR / "categories.db"

_CREATE_TABLE = """\
CREATE TABLE IF NOT EXISTS email_categories (
    entry_id   TEXT PRIMARY KEY,
    subject    TEXT,
    sender     TEXT,
    category   TEXT NOT NULL,
    confidence REAL NOT NULL,
    reasoning  TEXT,
    created_at TEXT DEFAULT (datetime('now'))
)
"""


class CategoryStore:
    """Thread-safe SQLite store for email categories.

    Each instance holds its own connection — create one per thread.
    """

    def __init__(self, db_path: str | Path | None = None) -> None:
        self._db_path = Path(db_path) if db_path else _DB_PATH
        self._db_path.parent.mkdir(parents=True, exist_ok=True)
        self._local = threading.local()

    @property
    def _conn(self) -> sqlite3.Connection:
        conn = getattr(self._local, "conn", None)
        if conn is None:
            conn = sqlite3.connect(str(self._db_path))
            conn.row_factory = sqlite3.Row
            conn.execute(_CREATE_TABLE)
            conn.commit()
            self._local.conn = conn
        return conn

    def save_category(
        self,
        entry_id: str,
        category: str,
        confidence: float,
        reasoning: str = "",
        subject: str = "",
        sender: str = "",
    ) -> None:
        self._conn.execute(
            """\
            INSERT OR REPLACE INTO email_categories
                (entry_id, subject, sender, category, confidence, reasoning)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            (entry_id, subject, sender, category, confidence, reasoning),
        )
        self._conn.commit()

    def get_category(self, entry_id: str) -> dict | None:
        """Return {category, confidence, reasoning} or None."""
        row = self._conn.execute(
            "SELECT category, confidence, reasoning FROM email_categories WHERE entry_id = ?",
            (entry_id,),
        ).fetchone()
        if row is None:
            return None
        return {"category": row["category"], "confidence": row["confidence"], "reasoning": row["reasoning"]}

    def get_categories_bulk(self, entry_ids: list[str]) -> dict[str, dict]:
        """Return {entry_id: {category, confidence, reasoning}} for all found IDs."""
        if not entry_ids:
            return {}
        placeholders = ",".join("?" for _ in entry_ids)
        rows = self._conn.execute(
            f"SELECT entry_id, category, confidence, reasoning FROM email_categories WHERE entry_id IN ({placeholders})",
            entry_ids,
        ).fetchall()
        return {
            row["entry_id"]: {
                "category": row["category"],
                "confidence": row["confidence"],
                "reasoning": row["reasoning"],
            }
            for row in rows
        }

    def get_uncategorized(self, entry_ids: list[str]) -> list[str]:
        """Return entry_ids that do NOT have a saved category."""
        if not entry_ids:
            return []
        existing = self.get_categories_bulk(entry_ids)
        return [eid for eid in entry_ids if eid not in existing]

    def close(self) -> None:
        conn = getattr(self._local, "conn", None)
        if conn:
            conn.close()
            self._local.conn = None
