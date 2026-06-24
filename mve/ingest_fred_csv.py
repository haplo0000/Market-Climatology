"""Fetch FRED series via public CSV when API key unavailable."""

from __future__ import annotations

import csv
import io
import sqlite3
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

import requests
import yaml

from db import connect, upsert_observations
from paths import resolve_project_path

CSV_SERIES = {
    "credit_stress": ("BAA10Y", "https://fred.stlouisfed.org/graph/fredgraph.csv?id=BAA10Y", 1),
    "nfci": ("NFCI", "https://fred.stlouisfed.org/graph/fredgraph.csv?id=NFCI", 3),
    "yield_curve": ("T10Y2Y", "https://fred.stlouisfed.org/graph/fredgraph.csv?id=T10Y2Y", 1),
    "fed_funds": ("DFF", "https://fred.stlouisfed.org/graph/fredgraph.csv?id=DFF", 1),
    "cpi": ("CPIAUCSL", "https://fred.stlouisfed.org/graph/fredgraph.csv?id=CPIAUCSL", 20),
    "unemployment": ("UNRATE", "https://fred.stlouisfed.org/graph/fredgraph.csv?id=UNRATE", 20),
    "indprod": ("INDPRO", "https://fred.stlouisfed.org/graph/fredgraph.csv?id=INDPRO", 20),
}


def load_config(config_path: str | Path) -> dict[str, Any]:
    with open(config_path, encoding="utf-8") as f:
        return yaml.safe_load(f)


def _fetch_csv(url: str, value_col: str, start: str, lag: int) -> list[tuple[Any, ...]]:
    resp = requests.get(url, timeout=120)
    resp.raise_for_status()
    rows: list[tuple[Any, ...]] = []
    for r in csv.DictReader(io.StringIO(resp.text)):
        date = r.get("observation_date") or r.get("DATE")
        val = r.get(value_col) or r.get("VALUE")
        if not date or val is None or str(val).strip() in ("", "."):
            continue
        if date < start:
            continue
        obs_dt = datetime.strptime(date, "%Y-%m-%d")
        release = (obs_dt + timedelta(days=lag)).strftime("%Y-%m-%d")
        rows.append((date, release, float(val)))
    return rows


def ingest_fred_csv(config_path: str | Path, db_path: str | Path | None = None) -> int:
    cfg = load_config(config_path)
    db_path = db_path or resolve_project_path(cfg["paths"]["sqlite_db"])
    start = cfg["meta"]["backfill_start"]
    conn = connect(db_path)

    payload: list[tuple[Any, ...]] = []
    for series_key, meta in cfg["fred"]["series"].items():
        if series_key not in CSV_SERIES:
            continue
        col, url, default_lag = CSV_SERIES[series_key]
        lag = int(meta.get("release_lag_days", default_lag))
        fred_id = meta["id"]
        for date, release, value in _fetch_csv(url, col, start, lag):
            payload.append((series_key, fred_id, date, release, value))

    count = upsert_observations(conn, payload)
    configured = set(cfg["fred"]["series"].keys())
    conn.execute(
        "DELETE FROM observations WHERE series_key NOT IN ({})".format(",".join("?" for _ in configured)),
        list(configured),
    )
    conn.commit()
    conn.close()
    return count


def extend_price_calendar_from_credit(conn: sqlite3.Connection, backfill: str) -> int:
    """Pad prices table with BAA10Y dates for pre-SPX history (L1/L2 only)."""
    min_price = conn.execute("SELECT MIN(observation_date) FROM prices").fetchone()[0]
    if min_price and min_price <= backfill:
        return 0
    baa_dates = [
        r[0]
        for r in conn.execute(
            """
            SELECT observation_date FROM observations
            WHERE series_key='credit_stress' AND observation_date >= ?
            ORDER BY observation_date
            """,
            (backfill,),
        ).fetchall()
    ]
    existing = {r[0] for r in conn.execute("SELECT observation_date FROM prices").fetchall()}
    new_rows = [(d, None, None, None, None, None, d) for d in baa_dates if d not in existing]
    if new_rows:
        conn.executemany(
            """
            INSERT OR IGNORE INTO prices
            (observation_date, open, high, low, close, volume, release_date)
            VALUES (?,?,?,?,?,?,?)
            """,
            new_rows,
        )
        conn.commit()
    return len(new_rows)
