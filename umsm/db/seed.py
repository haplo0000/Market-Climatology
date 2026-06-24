"""Seed reference data from YAML config."""

from __future__ import annotations

import sqlite3

from umsm.config import load_series_catalog

LAYER_CODE_TO_ID = {"L1": 1, "L2": 2, "L3": 3, "L4": 4, "L5": 5, "L6": 6}


def _series_row(series_id: str, spec: dict) -> tuple:
    layer_code = spec["primary_layer"]
    layer_id = LAYER_CODE_TO_ID[layer_code]
    is_price = 1 if spec.get("is_price_series") else 0

    if is_price and layer_id != 6:
        raise ValueError(
            f"series {series_id}: is_price_series requires primary_layer L6"
        )

    layer_role = spec.get("layer_role", "primary")

    if spec.get("fred_id"):
        source_id = "fred"
        fred_id = spec["fred_id"]
        yahoo_ticker = None
        series_name = spec.get("series_name", fred_id)
    else:
        source_id = spec.get("source", "yahoo")
        fred_id = None
        yahoo_ticker = spec.get("yahoo_ticker")
        series_name = spec.get("series_name", yahoo_ticker or series_id)

    return (
        series_id,
        source_id,
        fred_id,
        yahoo_ticker,
        layer_id,
        layer_code,
        series_name,
        spec["frequency"],
        int(spec.get("release_lag_days", 1)),
        is_price,
        1,
        layer_role,
    )


def seed_series_catalog(conn: sqlite3.Connection) -> int:
    """Upsert series_catalog rows from config/series_catalog.yaml."""
    catalog = load_series_catalog()
    rows = [_series_row(sid, spec) for sid, spec in catalog["series"].items()]

    conn.executemany(
        """
        INSERT INTO series_catalog (
            series_id, source_id, fred_id, yahoo_ticker,
            primary_layer_id, primary_layer_code, series_name,
            frequency, release_lag_days, is_price_series, active, layer_role
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(series_id) DO UPDATE SET
            source_id = excluded.source_id,
            fred_id = excluded.fred_id,
            yahoo_ticker = excluded.yahoo_ticker,
            primary_layer_id = excluded.primary_layer_id,
            primary_layer_code = excluded.primary_layer_code,
            series_name = excluded.series_name,
            frequency = excluded.frequency,
            release_lag_days = excluded.release_lag_days,
            is_price_series = excluded.is_price_series,
            active = excluded.active,
            layer_role = excluded.layer_role
        """,
        rows,
    )
    conn.commit()
    return len(rows)
