"""L4 Corporate Health — Stage 1: INDPRO cross-read + TCU primary (Rule L4-A)."""

from __future__ import annotations

import sqlite3
from datetime import datetime
from typing import Any

from umsm.layers.common import latest_as_of, latest_n_months

ESTIMATOR_VERSION = "v1-rules-l4-stage1"


def _indprod_yoy(conn: sqlite3.Connection, as_of: str, months: int) -> float | None:
    hist = latest_n_months(conn, "indprod", as_of, months)
    if len(hist) < months + 1:
        return None
    return (hist[0][0] / hist[months][0] - 1.0) * 100.0


def _delta_n_months(
    conn: sqlite3.Connection, series_id: str, as_of: str, months: int
) -> float | None:
    hist = latest_n_months(conn, series_id, as_of, months)
    if len(hist) < months + 1:
        return None
    return hist[0][0] - hist[months][0]


def _deteriorating(
    yoy: float | None, tcu: float | None, tcu_delta: float | None, rules: dict[str, Any]
) -> bool:
    r = rules["deteriorating"]
    if yoy is not None and yoy <= r["indprod_yoy_max"]:
        return True
    if (
        tcu is not None
        and tcu_delta is not None
        and tcu <= r["tcu_level_max"]
        and tcu_delta < 0
    ):
        return True
    return False


def _exceptional(yoy: float | None, tcu: float | None, rules: dict[str, Any]) -> bool:
    r = rules["exceptional"]
    if yoy is None or tcu is None:
        return False
    return yoy >= r["indprod_yoy_min"] and tcu >= r["tcu_level_min"]


def _weak(yoy: float | None, tcu: float | None, rules: dict[str, Any]) -> bool:
    r = rules["weak"]
    if yoy is not None and yoy <= r["indprod_yoy_max"]:
        return True
    if tcu is not None and tcu <= r["tcu_level_max"]:
        return True
    return False


def _strong(yoy: float | None, tcu: float | None, rules: dict[str, Any]) -> bool:
    r = rules["strong"]
    if yoy is not None and yoy >= r["indprod_yoy_min"]:
        return True
    if tcu is not None and tcu >= r["tcu_level_min"]:
        return True
    return False


def estimate_l4(conn: sqlite3.Connection, as_of: str, cfg: dict[str, Any]) -> dict[str, Any]:
    l4_cfg = cfg["l4"]
    rules = l4_cfg["rules"]
    lookback = int(l4_cfg.get("lookback_months", 12))
    mom_months = int(l4_cfg.get("mom_months", 3))

    indprod_yoy = _indprod_yoy(conn, as_of, lookback)
    indprod_mom_3m = _delta_n_months(conn, "indprod", as_of, mom_months)
    tcu_level, _, st_tcu = latest_as_of(conn, "capacity_util", as_of)
    tcu_delta_3m = _delta_n_months(conn, "capacity_util", as_of, mom_months)

    optimism, _, _ = latest_as_of(conn, "business_optimism", as_of)

    _, indprod_date, st_indprod = latest_as_of(conn, "indprod", as_of)

    core_present = sum(1 for v in (indprod_yoy, tcu_level) if v is not None)

    if core_present == 0:
        phase = rules.get("default", "stable")
        confidence = 0.20
        staleness = 9999.0
    else:
        phase = rules.get("default", "stable")
        if _deteriorating(indprod_yoy, tcu_level, tcu_delta_3m, rules):
            phase = "deteriorating"
        elif _exceptional(indprod_yoy, tcu_level, rules):
            phase = "exceptional"
        elif _weak(indprod_yoy, tcu_level, rules):
            phase = "weak"
        elif _strong(indprod_yoy, tcu_level, rules):
            phase = "strong"
        else:
            phase = "stable"

        confidence = 0.35 + 0.175 * core_present
        if optimism is not None:
            confidence += 0.15
        confidence = min(confidence, 0.80)

        staleness = max(st_indprod, st_tcu)
        if indprod_date or tcu_level is not None:
            ages = []
            as_dt = datetime.strptime(as_of, "%Y-%m-%d")
            if indprod_date:
                ages.append((as_dt - datetime.strptime(indprod_date, "%Y-%m-%d")).total_seconds() / 3600.0)
            tcu_row = conn.execute(
                """
                SELECT observation_date FROM observations
                WHERE series_id = 'capacity_util' AND release_date <= ?
                ORDER BY observation_date DESC, release_date DESC LIMIT 1
                """,
                (as_of,),
            ).fetchone()
            if tcu_row:
                ages.append(
                    (as_dt - datetime.strptime(tcu_row[0], "%Y-%m-%d")).total_seconds() / 3600.0
                )
            if ages:
                staleness = max(ages)

    return {
        "layer": "L4",
        "status": l4_cfg["status"],
        "field": l4_cfg["field"],
        "phase": phase,
        "confidence": confidence,
        "staleness_hours": staleness,
        "inputs": {
            "indprod_yoy_pct": indprod_yoy,
            "indprod_mom_3m": indprod_mom_3m,
            "tcu_level": tcu_level,
            "tcu_delta_3m": tcu_delta_3m,
            "business_optimism": optimism,
        },
        "cross_layer_reads": ["indprod"],
        "stage": "2C-1",
        "estimator_version": ESTIMATOR_VERSION,
        "rule_l4a": "business_activity_only",
    }
