"""L6 state estimation — ported verbatim from mve/states.py (MVE 1.3)."""

from __future__ import annotations

import sqlite3
from datetime import datetime
from typing import Any

from umsm.layers.common import price_history


def estimate_l6(conn: sqlite3.Connection, as_of: str, cfg: dict[str, Any]) -> dict[str, Any]:
    l6_cfg = cfg["l6"]
    fast = int(l6_cfg["sma_fast"])
    slow = int(l6_cfg["sma_slow"])
    df = price_history(conn, as_of, slow + 5)

    phase = "range"
    close = None
    staleness = 9999.0

    if len(df) >= slow:
        df = df.copy()
        df["sma_fast"] = df["close"].rolling(fast).mean()
        df["sma_slow"] = df["close"].rolling(slow).mean()
        last = df.iloc[-1]
        close = float(last["close"])
        sma_f = float(last["sma_fast"])
        sma_s = float(last["sma_slow"])
        band = l6_cfg.get("range_band_pct", 0.02)

        if close > sma_s * (1 + band) and sma_f > sma_s:
            phase = "uptrend"
        elif close < sma_s * (1 - band) and sma_f < sma_s:
            phase = "downtrend"
        else:
            phase = "range"

        obs_dt = datetime.strptime(str(last["date"]), "%Y-%m-%d")
        as_dt = datetime.strptime(as_of, "%Y-%m-%d")
        staleness = (as_dt - obs_dt).total_seconds() / 3600.0

    inputs = {"close": close}
    confidence = 0.85 if close is not None else 0.2
    return {
        "layer": "L6",
        "field": cfg["l6"]["field"],
        "phase": phase,
        "confidence": confidence,
        "staleness_hours": staleness,
        "inputs": inputs,
    }
