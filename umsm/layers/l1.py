"""L1 state estimation — ported verbatim from mve/states.py (MVE 1.3)."""

from __future__ import annotations

import sqlite3
from typing import Any

from umsm.layers.common import latest_as_of


def _l1_credit_stress_ok(
    credit: float | None,
    yc: float | None,
    hy_min: float,
    yc_max: float,
) -> bool:
    if credit is not None and credit >= hy_min:
        return True
    if yc is not None and yc <= yc_max:
        return True
    return False


def _l1_contraction(nfci: float | None, credit: float | None, yc: float | None, rules: dict[str, Any]) -> bool:
    if nfci is None or nfci < rules["contraction"]["nfci_min"]:
        return False
    return _l1_credit_stress_ok(
        credit,
        yc,
        rules["contraction"]["hy_spread_min"],
        rules["contraction"]["yield_curve_max"],
    )


def _l1_late_cycle(nfci: float | None, credit: float | None, yc: float | None, rules: dict[str, Any]) -> bool:
    if nfci is not None and nfci >= rules["late_cycle"]["nfci_min"]:
        return True
    if credit is not None and credit >= rules["late_cycle"]["hy_spread_min"]:
        return True
    if yc is not None and yc <= rules["late_cycle"]["yield_curve_max"]:
        return True
    return False


def estimate_l1(conn: sqlite3.Connection, as_of: str, cfg: dict[str, Any]) -> dict[str, Any]:
    nfci, _, st_nfci = latest_as_of(conn, "nfci", as_of)
    credit, _, st_credit = latest_as_of(conn, "credit_stress", as_of)
    yc, _, st_yc = latest_as_of(conn, "yield_curve", as_of)

    rules = cfg["l1"]["rules"]
    phase = cfg["l1"]["rules"].get("default", cfg["l1"].get("default", "expansion"))

    if _l1_contraction(nfci, credit, yc, rules):
        phase = "contraction"
    elif _l1_late_cycle(nfci, credit, yc, rules):
        phase = "late_cycle"
    else:
        phase = "expansion"

    staleness_vals = [s for s, v in ((st_nfci, nfci), (st_credit, credit), (st_yc, yc)) if v is not None]
    staleness = max(staleness_vals) if staleness_vals else 9999.0

    inputs = {"nfci": nfci, "credit_stress": credit, "yield_curve": yc}
    present = sum(1 for v in inputs.values() if v is not None)
    confidence = 0.4 + 0.4 * (present / 3.0)
    return {
        "layer": "L1",
        "field": cfg["l1"]["field"],
        "phase": phase,
        "confidence": confidence,
        "staleness_hours": staleness,
        "inputs": inputs,
    }
