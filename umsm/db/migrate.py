"""Apply ordered SQL migrations tracked in schema_migrations."""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from pathlib import Path

MIGRATIONS_DIR = Path(__file__).resolve().parent / "migrations"
SCHEMA_MIGRATIONS_TABLE = "schema_migrations"


@dataclass(frozen=True)
class MigrationStatus:
    db_exists: bool
    schema_migrations_present: bool
    applied: tuple[str, ...]
    pending: tuple[str, ...]

    @property
    def initialized(self) -> bool:
        return self.db_exists and len(self.pending) == 0 and len(self.applied) > 0


def _ensure_schema_migrations_table(conn: sqlite3.Connection) -> None:
    conn.execute(
        f"""
        CREATE TABLE IF NOT EXISTS {SCHEMA_MIGRATIONS_TABLE} (
            version TEXT PRIMARY KEY,
            applied_at TEXT NOT NULL DEFAULT (datetime('now'))
        )
        """
    )


def list_migration_files() -> list[Path]:
    return sorted(MIGRATIONS_DIR.glob("*.sql"))


def expected_versions() -> list[str]:
    return [path.stem for path in list_migration_files()]


def applied_versions(conn: sqlite3.Connection) -> list[str]:
    _ensure_schema_migrations_table(conn)
    rows = conn.execute(
        f"SELECT version FROM {SCHEMA_MIGRATIONS_TABLE} ORDER BY version"
    ).fetchall()
    return [row[0] for row in rows]


def pending_versions(conn: sqlite3.Connection) -> list[str]:
    applied = set(applied_versions(conn))
    return [version for version in expected_versions() if version not in applied]


def get_migration_status(conn: sqlite3.Connection, *, db_exists: bool) -> MigrationStatus:
    schema_present = False
    applied: list[str] = []
    pending = expected_versions()

    if db_exists:
        schema_present = conn.execute(
            "SELECT 1 FROM sqlite_master WHERE type = 'table' AND name = ?",
            (SCHEMA_MIGRATIONS_TABLE,),
        ).fetchone() is not None
        if schema_present:
            applied = applied_versions(conn)
            pending = pending_versions(conn)

    return MigrationStatus(
        db_exists=db_exists,
        schema_migrations_present=schema_present,
        applied=tuple(applied),
        pending=tuple(pending),
    )


def apply_migrations(conn: sqlite3.Connection) -> list[str]:
    """Apply all pending migrations. Returns version names applied."""
    _ensure_schema_migrations_table(conn)
    applied_now: list[str] = []

    for path in list_migration_files():
        version = path.stem
        if version in set(applied_versions(conn)):
            continue
        sql = path.read_text(encoding="utf-8")
        conn.executescript(sql)
        conn.execute(
            f"INSERT INTO {SCHEMA_MIGRATIONS_TABLE} (version) VALUES (?)",
            (version,),
        )
        conn.commit()
        applied_now.append(version)

    return applied_now
