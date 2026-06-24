"""Shared helpers for Phase 2E validation scripts."""

from __future__ import annotations

import json
import sqlite3
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from umsm.config import load_layers_config

UPSTREAM = ("L1", "L2", "L3", "L4", "L6")


def load_polarity_maps() -> dict:
    return load_layers_config()["l5"]["polarity_maps"]


def phase_to_polarity(layer: str, phase: str | None, maps: dict) -> int | None:
    if phase is None:
        return None
    m = maps.get(layer, {})
    if phase not in m:
        return None
    return int(m[phase])


def cohen_kappa(a: np.ndarray, b: np.ndarray) -> float | None:
    mask = np.isfinite(a) & np.isfinite(b)
    if mask.sum() < 2:
        return None
    x = a[mask].astype(int)
    y = b[mask].astype(int)
    labels = np.array([-1, 0, 1])
    agree = np.mean(x == y)
    px = np.array([(x == lb).mean() for lb in labels])
    py = np.array([(y == lb).mean() for lb in labels])
    pe = float(np.dot(px, py))
    if pe >= 1.0:
        return 1.0 if agree >= 1.0 else 0.0
    return float((agree - pe) / (1.0 - pe))


def load_aligned_layer_data(conn: sqlite3.Connection) -> tuple[list[str], dict[str, dict]]:
    conn.row_factory = sqlite3.Row
    rows = conn.execute(
        """
        SELECT as_of, layer_code, state_data, state_confidence, staleness_hours
        FROM layer_states
        WHERE layer_code IN ('L1','L2','L3','L4','L5','L6')
        ORDER BY as_of, layer_code
        """
    ).fetchall()
    by_date: dict[str, dict] = {}
    for r in rows:
        by_date.setdefault(r["as_of"], {})[r["layer_code"]] = {
            "phase": json.loads(r["state_data"]).get("phase"),
            "confidence": float(r["state_confidence"]),
            "staleness_hours": float(r["staleness_hours"] or 0.0),
            "state_data": json.loads(r["state_data"]),
        }
    dates = sorted(by_date.keys())
    maps = load_polarity_maps()
    data: dict[str, dict] = {"dates": dates, "by_date": by_date, "maps": maps}
    for code in UPSTREAM:
        pol = []
        for d in dates:
            st = by_date[d].get(code, {})
            pol.append(phase_to_polarity(code, st.get("phase"), maps))
        data[f"{code}_polarity"] = np.array(pol, dtype=float)
    return dates, data


def tcu_only_polarity(conn: sqlite3.Connection, dates: list[str]) -> np.ndarray:
    """Offline L4 polarity using TCU level only (INDPRO counterfactual proxy)."""
    conn.row_factory = sqlite3.Row
    rules = load_layers_config()["l4"]["rules"]
    weak_max = rules["weak"]["tcu_level_max"]
    strong_min = rules["strong"]["tcu_level_min"]
    exc_min = rules["exceptional"]["tcu_level_min"]
    out = np.full(len(dates), np.nan)
    for i, as_of in enumerate(dates):
        row = conn.execute(
            """
            SELECT value FROM observations
            WHERE series_id = 'capacity_util' AND release_date <= ?
            ORDER BY observation_date DESC, release_date DESC LIMIT 1
            """,
            (as_of,),
        ).fetchone()
        if not row:
            continue
        tcu = float(row[0])
        if tcu >= exc_min:
            out[i] = 1
        elif tcu >= strong_min:
            out[i] = 1
        elif tcu <= weak_max:
            out[i] = -1
        else:
            out[i] = 0
    return out
