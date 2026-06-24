"""Ingestion orchestrator — FRED API with CSV fallback, then Yahoo."""

from __future__ import annotations

import sqlite3
import uuid
from dataclasses import dataclass, field

from umsm.config import db_path, load_umsm_config
from umsm.db.connection import connect
from umsm.db.migrate import get_migration_status
from umsm.ingest.fred import ingest_fred
from umsm.ingest.fred_csv import ingest_fred_csv
from umsm.ingest.store import observation_counts_by_series
from umsm.ingest.yahoo import ingest_yahoo


@dataclass
class IngestResult:
    ingestion_id: str
    fred_rows: int = 0
    fred_source: str = ""
    yahoo_rows: int = 0
    counts_by_series: dict[str, int] = field(default_factory=dict)


def _require_initialized(conn: sqlite3.Connection) -> None:
    status = get_migration_status(conn, db_exists=True)
    if not status.initialized:
        raise RuntimeError("Database not initialized. Run: python -m umsm db init")


def run_ingest(*, skip_fred: bool = False, skip_yahoo: bool = False) -> IngestResult:
    path = db_path()
    if not path.exists():
        raise RuntimeError("Database not initialized. Run: python -m umsm db init")

    conn = connect(path)
    try:
        _require_initialized(conn)
        ingestion_id = str(uuid.uuid4())
        result = IngestResult(ingestion_id=ingestion_id)

        if not skip_fred:
            try:
                result.fred_rows = ingest_fred(conn, ingestion_id)
                result.fred_source = "api"
            except RuntimeError as exc:
                result.fred_rows = ingest_fred_csv(conn, ingestion_id)
                result.fred_source = f"csv (api unavailable: {exc})"

        if not skip_yahoo:
            result.yahoo_rows = ingest_yahoo(conn, ingestion_id)

        result.counts_by_series = observation_counts_by_series(conn)
    finally:
        conn.close()

    return result


def format_ingest_summary(result: IngestResult) -> str:
    cfg = load_umsm_config()
    lines = [
        "UMSM Ingest Complete",
        "====================",
        f"Ingestion ID: {result.ingestion_id}",
        f"Backfill:     {cfg['meta']['backfill_start']}",
    ]
    if result.fred_source:
        lines.append(f"FRED:         {result.fred_rows} rows ({result.fred_source})")
    if result.yahoo_rows:
        lines.append(f"Yahoo:        {result.yahoo_rows} rows")
    lines.append("")
    lines.append("Observations by series:")
    for series_id, count in result.counts_by_series.items():
        lines.append(f"  {series_id:16} {count}")
    return "\n".join(lines)
