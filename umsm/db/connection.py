"""SQLite connection helpers."""

from __future__ import annotations

import sqlite3
from pathlib import Path

from umsm.config import db_path


def connect(path: Path | str | None = None) -> sqlite3.Connection:
    """Open UMSM SQLite database with foreign keys enabled."""
    target = Path(path) if path is not None else db_path()
    target.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(target)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def table_exists(conn: sqlite3.Connection, table_name: str) -> bool:
    row = conn.execute(
        "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = ?",
        (table_name,),
    ).fetchone()
    return row is not None
