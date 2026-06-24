"""L2 state estimation — ported verbatim from mve/states.py (MVE 1.3)."""

from __future__ import annotations

import sqlite3
from datetime import datetime
from typing import Any

from umsm.layers.common import latest_n_months


def estimate_l2(conn: sqlite3.Connection, as_of: str, cfg: dict[str, Any]) -> dict[str, Any]:
    lookback = int(cfg["l2"].get("lookback_months", 3))
    un_hist = latest_n_months(conn, "unemployment", as_of, lookback)
    ind_hist = latest_n_months(conn, "indprod", as_of, lookback)
    cpi_hist = latest_n_months(conn, "cpi", as_of, 13)

    unemployment = un_hist[0][0] if un_hist else None
    unemployment_rising = len(un_hist) >= 2 and un_hist[0][0] > un_hist[1][0]
    indprod_falling = len(ind_hist) >= 2 and ind_hist[0][0] < ind_hist[1][0]

    cpi_yoy = None
    if len(cpi_hist) >= 13:
        cpi_yoy = (cpi_hist[0][0] / cpi_hist[12][0] - 1.0) * 100.0

    rules = cfg["l2"]["rules"]
    phase = cfg["l2"]["rules"].get("default", "expansion")

    if unemployment is not None:
        if unemployment >= rules["contraction"]["unemployment_min"] and unemployment_rising:
            phase = "contraction"
        elif unemployment_rising or indprod_falling or (cpi_yoy is not None and cpi_yoy > 4.0):
            phase = "slowdown"
        else:
            phase = "expansion"

    staleness = 720.0
    if un_hist:
        obs_dt = datetime.strptime(un_hist[0][1], "%Y-%m-%d")
        as_dt = datetime.strptime(as_of, "%Y-%m-%d")
        staleness = (as_dt - obs_dt).total_seconds() / 3600.0

    inputs = {
        "unemployment": unemployment,
        "unemployment_rising": unemployment_rising,
        "indprod_falling": indprod_falling,
        "cpi_yoy": cpi_yoy,
    }
    confidence = 0.75 if unemployment is not None else 0.35
    return {
        "layer": "L2",
        "field": cfg["l2"]["field"],
        "phase": phase,
        "confidence": confidence,
        "staleness_hours": staleness,
        "inputs": inputs,
    }
