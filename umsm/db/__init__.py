"""Database package — connection, migrations, seed."""

from umsm.db.connection import connect, table_exists
from umsm.db.migrate import MigrationStatus, apply_migrations, get_migration_status

__all__ = [
    "connect",
    "table_exists",
    "MigrationStatus",
    "apply_migrations",
    "get_migration_status",
]
