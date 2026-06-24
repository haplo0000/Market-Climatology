"""Persist observations and log layer-isolation violations."""

from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timezone
from typing import Any


class LayerIsolationError(RuntimeError):
    """Raised when ingest would violate price-data L6-only rule."""


def log_violation(
    conn: sqlite3.Connection,
    *,
    series_id: str | None,
    violation_type: str,
    details: dict[str, Any],
) -> None:
    conn.execute(
        """
        INSERT INTO layer_isolation_violations (series_id, violation_type, details)
        VALUES (?, ?, ?)
        """,
        (series_id, violation_type, json.dumps(details)),
    )
    conn.commit()


def assert_series_ingest_allowed(
    conn: sqlite3.Connection,
    *,
    series_id: str,
    source_id: str,
    primary_layer_id: int,
    is_price_series: int,
    block: bool = True,
) -> bool:
    """Enforce DATA_SOURCES R1: price data may only map to L6."""
    violations: list[tuple[str, dict[str, Any]]] = []

    if is_price_series and primary_layer_id != 6:
        violations.append(
            (
                "price_not_l6",
                {
                    "series_id": series_id,
                    "primary_layer_id": primary_layer_id,
                    "is_price_series": bool(is_price_series),
                },
            )
        )

    if source_id == "yahoo" and primary_layer_id != 6:
        violations.append(
            (
                "yahoo_non_l6",
                {
                    "series_id": series_id,
                    "primary_layer_id": primary_layer_id,
                    "source_id": source_id,
                },
            )
        )

    if source_id == "yahoo" and not is_price_series:
        violations.append(
            (
                "yahoo_non_price",
                {
                    "series_id": series_id,
                    "source_id": source_id,
                    "is_price_series": bool(is_price_series),
                },
            )
        )

    if not violations:
        return True

    for violation_type, details in violations:
        log_violation(conn, series_id=series_id, violation_type=violation_type, details=details)

    if block:
        detail = violations[0][1]
        raise LayerIsolationError(
            f"Layer isolation blocked ingest for {series_id}: {violations[0][0]} ({detail})"
        )
    return False


def upsert_observations(
    conn: sqlite3.Connection,
    rows: list[tuple[Any, ...]],
) -> int:
    conn.executemany(
        """
        INSERT INTO observations (
            series_id, observation_date, release_date, value,
            revision_number, ingestion_id, quality_flags
        ) VALUES (?, ?, ?, ?, 0, ?, ?)
        ON CONFLICT(series_id, observation_date, revision_number) DO UPDATE SET
            release_date = excluded.release_date,
            value = excluded.value,
            ingestion_id = excluded.ingestion_id,
            quality_flags = excluded.quality_flags,
            ingested_at = datetime('now')
        """,
        rows,
    )
    conn.commit()
    return len(rows)


def prune_stale_observations(conn: sqlite3.Connection) -> int:
    cur = conn.execute(
        """
        DELETE FROM observations
        WHERE series_id NOT IN (
            SELECT series_id FROM series_catalog WHERE active = 1
        )
        """
    )
    conn.commit()
    return cur.rowcount


def observation_counts_by_series(conn: sqlite3.Connection) -> dict[str, int]:
    rows = conn.execute(
        """
        SELECT series_id, COUNT(*) AS n
        FROM observations
        GROUP BY series_id
        ORDER BY series_id
        """
    ).fetchall()
    return {row[0]: row[1] for row in rows}


def utc_now_iso() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()
