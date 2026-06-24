"""Fetch SPX via yfinance.

Ported verbatim from mve/ingest_yahoo.py — download and release-lag logic unchanged;
close stored as observation value, OHLCV preserved in quality_flags for Step D.
"""

from __future__ import annotations

import json
import sqlite3
from datetime import datetime, timedelta
from typing import Any

import pandas as pd
import yfinance as yf

from umsm.config import load_umsm_config
from umsm.ingest.store import assert_series_ingest_allowed, upsert_observations


def _yahoo_series_rows(conn: sqlite3.Connection) -> list[sqlite3.Row]:
    return conn.execute(
        """
        SELECT series_id, yahoo_ticker, release_lag_days, primary_layer_id, is_price_series, source_id
        FROM series_catalog
        WHERE active = 1 AND source_id = 'yahoo' AND yahoo_ticker IS NOT NULL
        ORDER BY series_id
        """
    ).fetchall()


def ingest_yahoo(conn: sqlite3.Connection, ingestion_id: str) -> int:
    cfg = load_umsm_config()
    start = cfg["meta"]["backfill_start"]
    default_ticker = cfg["yahoo"]["ticker"]
    default_lag = int(cfg["yahoo"].get("release_lag_days", 1))

    total = 0
    for meta in _yahoo_series_rows(conn):
        assert_series_ingest_allowed(
            conn,
            series_id=meta["series_id"],
            source_id=meta["source_id"],
            primary_layer_id=int(meta["primary_layer_id"]),
            is_price_series=int(meta["is_price_series"]),
        )
        ticker = meta["yahoo_ticker"] or default_ticker
        lag = int(meta["release_lag_days"] or default_lag)

        df = yf.download(ticker, start=start, progress=False, auto_adjust=True)
        if df.empty:
            raise RuntimeError(f"No data returned for {ticker}")

        if isinstance(df.columns, pd.MultiIndex):
            df.columns = df.columns.get_level_values(0)

        rows: list[tuple[Any, ...]] = []
        for idx, row in df.iterrows():
            obs_date = idx.strftime("%Y-%m-%d") if hasattr(idx, "strftime") else str(idx)[:10]
            obs_dt = datetime.strptime(obs_date, "%Y-%m-%d")
            release = (obs_dt + timedelta(days=lag)).strftime("%Y-%m-%d")
            o = float(row.get("Open", row.get("open", 0)) or 0)
            h = float(row.get("High", row.get("high", 0)) or 0)
            lo = float(row.get("Low", row.get("low", 0)) or 0)
            c = float(row.get("Close", row.get("close", 0)) or 0)
            v = float(row.get("Volume", row.get("volume", 0)) or 0)
            flags = json.dumps({"open": o, "high": h, "low": lo, "close": c, "volume": v})
            rows.append((meta["series_id"], obs_date, release, c, ingestion_id, flags))

        total += upsert_observations(conn, rows)

    return total
