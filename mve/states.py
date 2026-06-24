"""Rule-based daily state estimation for L1, L2, L6."""

from __future__ import annotations

import json
import sqlite3
from datetime import datetime
from pathlib import Path
from typing import Any

import numpy as np
import pandas as pd
import yaml


def load_config(config_path: str | Path) -> dict[str, Any]:
    with open(config_path, encoding="utf-8") as f:
        return yaml.safe_load(f)


def _latest_as_of(conn: sqlite3.Connection, series_key: str, as_of: str) -> tuple[float | None, str | None, float]:
    row = conn.execute(
        """
        SELECT value, observation_date, release_date
        FROM observations
        WHERE series_key = ? AND release_date <= ?
        ORDER BY observation_date DESC, release_date DESC
        LIMIT 1
        """,
        (series_key, as_of),
    ).fetchone()
    if not row:
        return None, None, 9999.0
    obs_dt = datetime.strptime(row["observation_date"], "%Y-%m-%d")
    as_dt = datetime.strptime(as_of, "%Y-%m-%d")
    staleness = (as_dt - obs_dt).total_seconds() / 3600.0
    return float(row["value"]), row["observation_date"], staleness


def _latest_n_months(
    conn: sqlite3.Connection, series_key: str, as_of: str, months: int
) -> list[tuple[float, str]]:
    rows = conn.execute(
        """
        SELECT value, observation_date
        FROM observations
        WHERE series_key = ? AND release_date <= ?
        ORDER BY observation_date DESC
        LIMIT ?
        """,
        (series_key, as_of, months + 1),
    ).fetchall()
    return [(float(r["value"]), r["observation_date"]) for r in rows]


def _price_history(conn: sqlite3.Connection, as_of: str, min_rows: int) -> pd.DataFrame:
    rows = conn.execute(
        """
        SELECT observation_date, close
        FROM prices
        WHERE release_date <= ?
        ORDER BY observation_date
        """,
        (as_of,),
    ).fetchall()
    if not rows:
        return pd.DataFrame(columns=["date", "close"])
    df = pd.DataFrame({"date": [r["observation_date"] for r in rows], "close": [r["close"] for r in rows]})
    return df.tail(max(min_rows, len(df)))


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
    nfci, _, st_nfci = _latest_as_of(conn, "nfci", as_of)
    credit, _, st_credit = _latest_as_of(conn, "credit_stress", as_of)
    yc, _, st_yc = _latest_as_of(conn, "yield_curve", as_of)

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
    return {"layer": "L1", "phase": phase, "confidence": confidence, "staleness_hours": staleness, "inputs": inputs}


def estimate_l2(conn: sqlite3.Connection, as_of: str, cfg: dict[str, Any]) -> dict[str, Any]:
    lookback = int(cfg["l2"].get("lookback_months", 3))
    un_hist = _latest_n_months(conn, "unemployment", as_of, lookback)
    ind_hist = _latest_n_months(conn, "indprod", as_of, lookback)
    cpi_hist = _latest_n_months(conn, "cpi", as_of, 13)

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
    return {"layer": "L2", "phase": phase, "confidence": confidence, "staleness_hours": staleness, "inputs": inputs}


def estimate_l6(conn: sqlite3.Connection, as_of: str, cfg: dict[str, Any]) -> dict[str, Any]:
    l6_cfg = cfg["l6"]
    fast = int(l6_cfg["sma_fast"])
    slow = int(l6_cfg["sma_slow"])
    df = _price_history(conn, as_of, slow + 5)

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
    return {"layer": "L6", "phase": phase, "confidence": confidence, "staleness_hours": staleness, "inputs": inputs}


def compute_all_states(conn: sqlite3.Connection, config_path: str | Path) -> int:
    cfg = load_config(config_path)
    dates = [
        r[0]
        for r in conn.execute(
            """
            SELECT DISTINCT observation_date FROM prices
            WHERE observation_date >= ?
            ORDER BY observation_date
            """,
            (cfg["meta"]["backfill_start"],),
        ).fetchall()
    ]

    rows = []
    for d in dates:
        for estimator in (estimate_l1, estimate_l2, estimate_l6):
            st = estimator(conn, d, cfg)
            rows.append(
                (
                    d,
                    st["layer"],
                    st["phase"],
                    st["confidence"],
                    st["staleness_hours"],
                    json.dumps(st["inputs"]),
                )
            )

    conn.execute("DELETE FROM daily_states")
    conn.executemany(
        """
        INSERT INTO daily_states (observation_date, layer, phase, confidence, staleness_hours, inputs_json)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        rows,
    )
    conn.commit()
    return len(rows)


def phase_to_numeric(phase: str, layer: str, cfg: dict[str, Any]) -> int:
    key = {"L1": "l1", "L2": "l2", "L6": "l6"}[layer]
    values = cfg[key]["values"]
    return values.index(phase) if phase in values else -1


def build_state_matrix(conn: sqlite3.Connection, config_path: str | Path) -> pd.DataFrame:
    cfg = load_config(config_path)
    df = pd.read_sql_query(
        """
        SELECT observation_date, layer, phase
        FROM daily_states
        ORDER BY observation_date
        """,
        conn,
    )
    wide = df.pivot(index="observation_date", columns="layer", values="phase").dropna()
    for layer in ("L1", "L2", "L6"):
        wide[f"{layer}_n"] = wide[layer].apply(lambda p: phase_to_numeric(p, layer, cfg))
    return wide


if __name__ == "__main__":
    from db import connect

    root = Path(__file__).resolve().parent
    cfg = load_config(root / "config.yaml")
    c = connect(cfg["paths"]["sqlite_db"])
    n = compute_all_states(c, root / "config.yaml")
    print(f"Computed {n} daily state rows.")
