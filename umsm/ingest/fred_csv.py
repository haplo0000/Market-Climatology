"""Fetch FRED series via public CSV when API key unavailable.

Ported verbatim from mve/ingest_fred_csv.py — CSV URLs, parsing, and lag logic unchanged.
"""

from __future__ import annotations

import csv
import io
import sqlite3
from datetime import datetime, timedelta
from typing import Any

import requests

from umsm.config import load_umsm_config
from umsm.ingest.store import assert_series_ingest_allowed, prune_stale_observations, upsert_observations

CSV_SERIES = {
    "credit_stress": ("BAA10Y", "https://fred.stlouisfed.org/graph/fredgraph.csv?id=BAA10Y", 1),
    "nfci": ("NFCI", "https://fred.stlouisfed.org/graph/fredgraph.csv?id=NFCI", 3),
    "yield_curve": ("T10Y2Y", "https://fred.stlouisfed.org/graph/fredgraph.csv?id=T10Y2Y", 1),
    "fed_funds": ("DFF", "https://fred.stlouisfed.org/graph/fredgraph.csv?id=DFF", 1),
    "cpi": ("CPIAUCSL", "https://fred.stlouisfed.org/graph/fredgraph.csv?id=CPIAUCSL", 20),
    "unemployment": ("UNRATE", "https://fred.stlouisfed.org/graph/fredgraph.csv?id=UNRATE", 20),
    "indprod": ("INDPRO", "https://fred.stlouisfed.org/graph/fredgraph.csv?id=INDPRO", 20),
    "consumer_sentiment": ("UMCSENT", "https://fred.stlouisfed.org/graph/fredgraph.csv?id=UMCSENT", 20),
    "vix_context": ("VIXCLS", "https://fred.stlouisfed.org/graph/fredgraph.csv?id=VIXCLS", 1),
    "capacity_util": ("TCU", "https://fred.stlouisfed.org/graph/fredgraph.csv?id=TCU", 20),
}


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


def ingest_fred_csv(conn: sqlite3.Connection, ingestion_id: str) -> int:
    cfg = load_umsm_config()
    start = cfg["meta"]["backfill_start"]

    payload: list[tuple[Any, ...]] = []
    catalog_rows = conn.execute(
        """
        SELECT series_id, fred_id, release_lag_days, primary_layer_id, is_price_series, source_id
        FROM series_catalog
        WHERE active = 1 AND source_id = 'fred'
        ORDER BY series_id
        """
    ).fetchall()

    for meta in catalog_rows:
        series_key = meta["series_id"]
        if series_key not in CSV_SERIES:
            continue
        assert_series_ingest_allowed(
            conn,
            series_id=series_key,
            source_id=meta["source_id"],
            primary_layer_id=int(meta["primary_layer_id"]),
            is_price_series=int(meta["is_price_series"]),
        )
        col, url, default_lag = CSV_SERIES[series_key]
        lag = int(meta["release_lag_days"] or default_lag)
        for date, release, value in _fetch_csv(url, col, start, lag):
            payload.append((series_key, date, release, value, ingestion_id, "{}"))

    count = upsert_observations(conn, payload)
    prune_stale_observations(conn)
    return count
