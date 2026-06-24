"""L3 Psychology — Stage 1: UMCSENT primary, VIXCLS context-only."""

from __future__ import annotations

import sqlite3
from datetime import datetime
from typing import Any

from umsm.layers.common import latest_as_of, latest_n_months

ESTIMATOR_VERSION = "v1-rules-l3-stage1"


def _fear(umcsent: float | None, delta: float | None, rules: dict[str, Any]) -> bool:
    r = rules["fear"]
    if umcsent is not None and umcsent <= r["umcsent_max"]:
        return True
    if delta is not None and delta <= r["umcsent_delta_3m_max"]:
        return True
    return False


def _euphoria(umcsent: float | None, delta: float | None, rules: dict[str, Any]) -> bool:
    r = rules["euphoria"]
    if umcsent is None or delta is None:
        return False
    return umcsent >= r["umcsent_min"] and delta >= r["umcsent_delta_3m_min"]


def _caution(umcsent: float | None, delta: float | None, rules: dict[str, Any]) -> bool:
    r = rules["caution"]
    if umcsent is not None and umcsent <= r["umcsent_max"]:
        return True
    if delta is not None and delta <= r["umcsent_delta_3m_max"]:
        return True
    return False


def _optimism(umcsent: float | None, rules: dict[str, Any]) -> bool:
    r = rules["optimism"]
    return umcsent is not None and umcsent >= r["umcsent_min"]


def estimate_l3(conn: sqlite3.Connection, as_of: str, cfg: dict[str, Any]) -> dict[str, Any]:
    l3_cfg = cfg["l3"]
    rules = l3_cfg["rules"]
    lookback = int(l3_cfg.get("lookback_months", 3))

    umcsent, umcsent_date, st_umcsent = latest_as_of(conn, "consumer_sentiment", as_of)
    umcsent_hist = latest_n_months(conn, "consumer_sentiment", as_of, lookback)
    umcsent_delta_3m = None
    if len(umcsent_hist) >= lookback + 1:
        umcsent_delta_3m = umcsent_hist[0][0] - umcsent_hist[lookback][0]

    vix, _, st_vix = latest_as_of(conn, "vix_context", as_of)

    phase = rules.get("default", "neutral")
    if umcsent is None:
        phase = "neutral"
    elif _fear(umcsent, umcsent_delta_3m, rules):
        phase = "fear"
    elif _euphoria(umcsent, umcsent_delta_3m, rules):
        phase = "euphoria"
    elif _caution(umcsent, umcsent_delta_3m, rules):
        phase = "caution"
    elif _optimism(umcsent, rules):
        phase = "optimism"
    else:
        phase = "neutral"

    if umcsent is None:
        confidence = 0.20
        staleness = 9999.0
    else:
        confidence = 0.50
        if umcsent_delta_3m is not None:
            confidence = 0.65
        staleness = st_umcsent
        if umcsent_date:
            obs_dt = datetime.strptime(umcsent_date, "%Y-%m-%d")
            as_dt = datetime.strptime(as_of, "%Y-%m-%d")
            staleness = (as_dt - obs_dt).total_seconds() / 3600.0

    return {
        "layer": "L3",
        "status": l3_cfg["status"],
        "field": l3_cfg["field"],
        "phase": phase,
        "confidence": confidence,
        "staleness_hours": staleness,
        "inputs": {
            "consumer_sentiment": umcsent,
            "umcsent_delta_3m": umcsent_delta_3m,
            "vix_context": vix,
        },
        "context": {
            "vix_context": {
                "value": vix,
                "role": "context",
                "used_for_phase": False,
                "staleness_hours": st_vix if vix is not None else None,
            }
        },
        "stage": "2B-1",
        "estimator_version": ESTIMATOR_VERSION,
    }
