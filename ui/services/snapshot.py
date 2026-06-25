"""Snapshot helpers for UI — read-only."""

from __future__ import annotations

import sqlite3
from typing import Any

from umsm.snapshot.composer import fetch_snapshot
from umsm.snapshot.staleness import staleness_band, staleness_label

LAYER_ORDER = ("L1", "L2", "L3", "L4", "L5", "L6")


def corpus_bounds(conn: sqlite3.Connection) -> tuple[str | None, str | None, str | None]:
    row = conn.execute(
        """
        SELECT
            MIN(snapshot_date),
            MAX(snapshot_date),
            (SELECT snapshot_date FROM system_snapshots ORDER BY snapshot_date DESC LIMIT 1)
        FROM system_snapshots
        """
    ).fetchone()
    if not row or row[2] is None:
        return None, None, None
    return row[0], row[1], row[2]


def suggest_nearest_date(conn: sqlite3.Connection, requested: str) -> str | None:
    before = conn.execute(
        """
        SELECT snapshot_date FROM system_snapshots
        WHERE snapshot_date <= ?
        ORDER BY snapshot_date DESC LIMIT 1
        """,
        (requested,),
    ).fetchone()
    after = conn.execute(
        """
        SELECT snapshot_date FROM system_snapshots
        WHERE snapshot_date >= ?
        ORDER BY snapshot_date ASC LIMIT 1
        """,
        (requested,),
    ).fetchone()
    if before and after:
        return before[0] if before[0] == after[0] else before[0]
    if before:
        return before[0]
    if after:
        return after[0]
    return None


def load_snapshot(conn: sqlite3.Connection, snapshot_date: str | None) -> dict[str, Any] | None:
    return fetch_snapshot(conn, snapshot_date)


def layer_staleness_band(snapshot: dict[str, Any], layer_code: str) -> tuple[str, str]:
    sm = snapshot.get("staleness_map") or {}
    info = sm.get(layer_code, {})
    hours = info.get("hours")
    band = staleness_band(hours if isinstance(hours, (int, float)) else None)
    return band, staleness_label(band)
