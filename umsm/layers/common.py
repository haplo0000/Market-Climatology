"""UMSM DB adapters for MVE 1.3 state queries (series_id + observations schema)."""

from __future__ import annotations

import sqlite3
from datetime import datetime

import pandas as pd

SPX_SERIES_ID = "spx_close"


def latest_as_of(
    conn: sqlite3.Connection, series_id: str, as_of: str
) -> tuple[float | None, str | None, float]:
    row = conn.execute(
        """
        SELECT value, observation_date, release_date
        FROM observations
        WHERE series_id = ? AND release_date <= ?
        ORDER BY observation_date DESC, release_date DESC
        LIMIT 1
        """,
        (series_id, as_of),
    ).fetchone()
    if not row:
        return None, None, 9999.0
    obs_dt = datetime.strptime(row["observation_date"], "%Y-%m-%d")
    as_dt = datetime.strptime(as_of, "%Y-%m-%d")
    staleness = (as_dt - obs_dt).total_seconds() / 3600.0
    return float(row["value"]), row["observation_date"], staleness


def latest_n_months(
    conn: sqlite3.Connection, series_id: str, as_of: str, months: int
) -> list[tuple[float, str]]:
    rows = conn.execute(
        """
        SELECT value, observation_date
        FROM observations
        WHERE series_id = ? AND release_date <= ?
        ORDER BY observation_date DESC
        LIMIT ?
        """,
        (series_id, as_of, months + 1),
    ).fetchall()
    return [(float(r["value"]), r["observation_date"]) for r in rows]


def price_history(conn: sqlite3.Connection, as_of: str, min_rows: int) -> pd.DataFrame:
    rows = conn.execute(
        """
        SELECT observation_date, value AS close
        FROM observations
        WHERE series_id = ? AND release_date <= ?
        ORDER BY observation_date
        """,
        (SPX_SERIES_ID, as_of),
    ).fetchall()
    if not rows:
        return pd.DataFrame(columns=["date", "close"])
    df = pd.DataFrame(
        {"date": [r["observation_date"] for r in rows], "close": [r["close"] for r in rows]}
    )
    return df.tail(max(min_rows, len(df)))
