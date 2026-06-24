"""Phase 2E E1 — MVE parity analysis (WP5). Measure only; read-only on mve/."""

from __future__ import annotations

import json
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

PARITY_DATES = [
    "1987-10-19",
    "1998-10-08",
    "2008-10-10",
    "2009-03-09",
    "2011-08-08",
    "2015-08-24",
    "2018-12-24",
    "2020-03-23",
    "2022-06-16",
    "2026-06-24",
]

LAYERS = ("L1", "L2", "L6")
CONF_TOLERANCE = 0.001


def _mve_layer_code(layer: str) -> str:
    return layer  # MVE uses L1, L2, L6 in daily_states.layer


def load_umsm(conn: sqlite3.Connection, as_of: str) -> dict[str, dict | None]:
    out: dict[str, dict | None] = {}
    for layer in LAYERS:
        row = conn.execute(
            """
            SELECT state_data, state_confidence
            FROM layer_states
            WHERE layer_code = ? AND as_of = ?
            """,
            (layer, as_of),
        ).fetchone()
        if not row:
            out[layer] = None
            continue
        sd = json.loads(row["state_data"])
        out[layer] = {
            "phase": sd.get("phase"),
            "confidence": float(row["state_confidence"]),
        }
    return out


def load_mve(conn: sqlite3.Connection, as_of: str) -> dict[str, dict | None]:
    out: dict[str, dict | None] = {}
    for layer in LAYERS:
        row = conn.execute(
            """
            SELECT phase, confidence
            FROM daily_states
            WHERE layer = ? AND observation_date = ?
            """,
            (layer, as_of),
        ).fetchone()
        if not row:
            out[layer] = None
            continue
        out[layer] = {"phase": row["phase"], "confidence": float(row["confidence"])}
    return out


def nearest_mve_date(conn: sqlite3.Connection, target: str) -> str | None:
    """Find closest MVE date <= target with all three layers (diagnostic only)."""
    row = conn.execute(
        """
        SELECT observation_date FROM daily_states
        WHERE observation_date <= ?
        GROUP BY observation_date
        HAVING COUNT(DISTINCT layer) = 3
        ORDER BY observation_date DESC
        LIMIT 1
        """,
        (target,),
    ).fetchone()
    return row[0] if row else None


def run(umsm_path: Path, mve_path: Path) -> dict:
    uconn = sqlite3.connect(umsm_path)
    uconn.row_factory = sqlite3.Row
    mconn = sqlite3.connect(mve_path)
    mconn.row_factory = sqlite3.Row

    rows: list[dict] = []
    phase_mismatches = 0
    conf_mismatches = 0
    missing_umsm = 0
    missing_mve = 0

    try:
        for as_of in PARITY_DATES:
            u = load_umsm(uconn, as_of)
            m = load_mve(mconn, as_of)
            for layer in LAYERS:
                ur = u.get(layer)
                mr = m.get(layer)
                phase_match = None
                conf_match = None
                status = "ok"

                if ur is None:
                    missing_umsm += 1
                    status = "missing_umsm"
                if mr is None:
                    missing_mve += 1
                    status = "missing_mve" if status == "ok" else "missing_both"

                if ur and mr:
                    phase_match = ur["phase"] == mr["phase"]
                    conf_match = abs(ur["confidence"] - mr["confidence"]) <= CONF_TOLERANCE
                    if not phase_match:
                        phase_mismatches += 1
                        status = "phase_mismatch"
                    elif not conf_match:
                        conf_mismatches += 1
                        status = "conf_mismatch"

                rows.append(
                    {
                        "date": as_of,
                        "layer": layer,
                        "umsm_phase": ur["phase"] if ur else None,
                        "mve_phase": mr["phase"] if mr else None,
                        "umsm_conf": ur["confidence"] if ur else None,
                        "mve_conf": mr["confidence"] if mr else None,
                        "phase_match": phase_match,
                        "conf_match": conf_match,
                        "status": status,
                    }
                )
    finally:
        uconn.close()
        mconn.close()

    total_checks = len(PARITY_DATES) * len(LAYERS)
    phase_ok = phase_mismatches == 0 and missing_umsm == 0 and missing_mve == 0

    if not phase_ok:
        verdict = "FAIL"
    elif conf_mismatches > 0:
        verdict = "CONDITIONAL"
    else:
        verdict = "PASS"

    return {
        "parity_dates": PARITY_DATES,
        "rows": rows,
        "phase_mismatches": phase_mismatches,
        "conf_mismatches": conf_mismatches,
        "missing_umsm": missing_umsm,
        "missing_mve": missing_mve,
        "total_checks": total_checks,
        "verdict_g5": verdict,
    }


if __name__ == "__main__":
    res = run(ROOT / "data" / "umsm.sqlite", ROOT / "mve" / "data" / "mve.sqlite")
    print("verdict_g5", res["verdict_g5"])
    print("phase_mismatches", res["phase_mismatches"])
    for r in res["rows"]:
        if r["status"] != "ok":
            print(r)
