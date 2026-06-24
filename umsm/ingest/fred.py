"""Fetch FRED series and store with conservative release-date lags.

Ported verbatim from mve/ingest_fred.py — fetch/lag logic unchanged;
series list and persistence adapted for UMSM series_catalog + observations.
"""

from __future__ import annotations

import os
import sqlite3
from datetime import datetime, timedelta
from typing import Any

import requests

from umsm.config import load_umsm_config
from umsm.ingest.store import assert_series_ingest_allowed, prune_stale_observations, upsert_observations


def _release_date(obs_date: datetime, lag_days: int) -> str:
    return (obs_date + timedelta(days=lag_days)).strftime("%Y-%m-%d")


def fetch_fred_series(
    api_key: str,
    series_id: str,
    start: str,
    base_url: str,
) -> list[tuple[str, float]]:
    params = {
        "series_id": series_id,
        "api_key": api_key,
        "file_type": "json",
        "observation_start": start,
        "sort_order": "asc",
    }
    resp = requests.get(base_url, params=params, timeout=60)
    resp.raise_for_status()
    data = resp.json()
    out: list[tuple[str, float]] = []
    for obs in data.get("observations", []):
        val = obs.get("value")
        if val in (".", None, ""):
            continue
        out.append((obs["date"], float(val)))
    return out


def _fred_series_rows(conn: sqlite3.Connection) -> list[sqlite3.Row]:
    return conn.execute(
        """
        SELECT series_id, fred_id, release_lag_days, primary_layer_id, is_price_series, source_id
        FROM series_catalog
        WHERE active = 1 AND source_id = 'fred' AND fred_id IS NOT NULL
        ORDER BY series_id
        """
    ).fetchall()


def ingest_fred(conn: sqlite3.Connection, ingestion_id: str) -> int:
    cfg = load_umsm_config()
    api_key = os.environ.get(cfg["fred"]["api_key_env"], "")
    if not api_key:
        raise RuntimeError(
            f"Set {cfg['fred']['api_key_env']} environment variable for FRED API access."
        )

    start = cfg["meta"]["backfill_start"]
    base_url = cfg["fred"]["base_url"]

    rows: list[tuple[Any, ...]] = []
    for meta in _fred_series_rows(conn):
        assert_series_ingest_allowed(
            conn,
            series_id=meta["series_id"],
            source_id=meta["source_id"],
            primary_layer_id=int(meta["primary_layer_id"]),
            is_price_series=int(meta["is_price_series"]),
        )
        lag = int(meta["release_lag_days"])
        fred_id = meta["fred_id"]
        observations = fetch_fred_series(api_key, fred_id, start, base_url)
        for obs_date_str, value in observations:
            obs_dt = datetime.strptime(obs_date_str, "%Y-%m-%d")
            release = _release_date(obs_dt, lag)
            rows.append((meta["series_id"], obs_date_str, release, value, ingestion_id, "{}"))

    count = upsert_observations(conn, rows)
    prune_stale_observations(conn)
    return count
