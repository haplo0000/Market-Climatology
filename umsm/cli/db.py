"""Database initialization commands."""

from __future__ import annotations

from umsm.config import db_path
from umsm.db.connection import connect
from umsm.db.migrate import apply_migrations, expected_versions, get_migration_status
from umsm.db.seed import seed_series_catalog


def run_db_init() -> int:
    path = db_path()
    conn = connect(path)
    try:
        applied = apply_migrations(conn)
        seeded = seed_series_catalog(conn)
        status = get_migration_status(conn, db_exists=True)
    finally:
        conn.close()

    print("UMSM database initialized")
    print(f"  Path:       {path}")
    print(f"  Migrations: {len(status.applied)}/{len(expected_versions())} applied")
    if applied:
        print(f"  Applied:    {', '.join(applied)}")
    print(f"  Catalog:    {seeded} series seeded from config/series_catalog.yaml")
    return 0
