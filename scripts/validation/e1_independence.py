"""Phase 2E E1 — Layer independence analysis (WP1). Measure only."""

from __future__ import annotations

import json
import sqlite3
import sys
from itertools import combinations
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from umsm.config import load_layers_config

UPSTREAM = ("L1", "L2", "L3", "L4", "L6")
EXPLAINED_HIGH_RHO = {
    frozenset({"L2", "L4"}): "indprod_shared_signal (PHASE_2C)",
    frozenset({"L3", "L6"}): "psychology_price_feedback (seed graph)",
}
PARITY_EXPLAINED_KAPPA = {
    frozenset({"L2", "L4"}): "indprod_shared_signal",
    frozenset({"L3", "L6"}): "psychology_price_feedback",
}

# Gates from PHASE_2E_VALIDATION_PLAN.md
RHO_FAIL_PAIR = 0.85
RHO_FAIL_MEAN = 0.65
RHO_CONDITIONAL_MEAN = 0.50
KAPPA_REDUNDANCY_FLAG = 0.60


def pair_key(a: str, b: str) -> str:
    return f"{a}-{b}" if a < b else f"{b}-{a}"


def load_polarity_maps() -> dict[str, dict[str, int]]:
    cfg = load_layers_config()
    return cfg["l5"]["polarity_maps"]


def phase_to_polarity(layer: str, phase: str | None, maps: dict) -> int | None:
    if phase is None:
        return None
    m = maps.get(layer, {})
    if phase not in m:
        return None
    return int(m[phase])


def load_layer_frames(conn: sqlite3.Connection) -> dict[str, dict]:
    """Return per-layer arrays aligned by as_of index."""
    rows = conn.execute(
        """
        SELECT as_of, layer_code, state_data, state_confidence, staleness_hours
        FROM layer_states
        WHERE layer_code IN ('L1','L2','L3','L4','L6')
        ORDER BY as_of, layer_code
        """
    ).fetchall()

    by_date: dict[str, dict[str, dict]] = {}
    for r in rows:
        by_date.setdefault(r["as_of"], {})[r["layer_code"]] = {
            "phase": json.loads(r["state_data"]).get("phase"),
            "confidence": float(r["state_confidence"]),
            "staleness_hours": float(r["staleness_hours"] or 0.0),
        }

    dates = sorted(by_date.keys())
    maps = load_polarity_maps()
    out: dict[str, dict] = {"dates": dates}
    for code in UPSTREAM:
        pol = []
        conf = []
        stale = []
        for d in dates:
            st = by_date[d].get(code, {})
            p = phase_to_polarity(code, st.get("phase"), maps)
            pol.append(p)
            conf.append(st.get("confidence"))
            stale.append(st.get("staleness_hours", 0.0))
        out[code] = {
            "polarity": np.array(pol, dtype=float),
            "confidence": np.array(conf, dtype=float),
            "staleness_hours": np.array(stale, dtype=float),
        }
    return out


def cohen_kappa(a: np.ndarray, b: np.ndarray) -> float | None:
    """κ on paired finite values (polarity -1,0,1)."""
    mask = np.isfinite(a) & np.isfinite(b)
    if mask.sum() < 2:
        return None
    x = a[mask].astype(int)
    y = b[mask].astype(int)
    labels = np.array([-1, 0, 1])
    n = len(x)
    agree = np.mean(x == y)
    px = np.array([(x == lb).mean() for lb in labels])
    py = np.array([(y == lb).mean() for lb in labels])
    pe = float(np.dot(px, py))
    if pe >= 1.0:
        return 1.0 if agree >= 1.0 else 0.0
    return float((agree - pe) / (1.0 - pe))


def abs_rho_pair(layer_a: dict, layer_b: dict) -> float | None:
    """Mean |ρ| across polarity, confidence, staleness_hours feature series."""
    rhos: list[float] = []
    for key in ("polarity", "confidence", "staleness_hours"):
        a = layer_a[key]
        b = layer_b[key]
        mask = np.isfinite(a) & np.isfinite(b)
        if mask.sum() < 30:
            continue
        x = a[mask]
        y = b[mask]
        if np.std(x) < 1e-12 or np.std(y) < 1e-12:
            rhos.append(0.0)
            continue
        rhos.append(float(abs(np.corrcoef(x, y)[0, 1])))
    return float(np.mean(rhos)) if rhos else None


def run(db_path: Path) -> dict:
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    try:
        data = load_layer_frames(conn)
    finally:
        conn.close()

    n_dates = len(data["dates"])
    pairs = list(combinations(UPSTREAM, 2))
    kappa_matrix: dict[str, float | None] = {}
    rho_matrix: dict[str, float | None] = {}
    agreement_matrix: dict[str, float | None] = {}

    feats = {code: data[code] for code in UPSTREAM}

    for a, b in pairs:
        pk = pair_key(a, b)
        pa = data[a]["polarity"]
        pb = data[b]["polarity"]
        mask = np.isfinite(pa) & np.isfinite(pb)
        agreement_matrix[pk] = float(np.mean(pa[mask] == pb[mask])) if mask.sum() else None
        kappa_matrix[pk] = cohen_kappa(pa, pb)
        rho_matrix[pk] = abs_rho_pair(feats[a], feats[b])

    rho_vals = [v for v in rho_matrix.values() if v is not None]
    mean_rho = float(np.mean(rho_vals)) if rho_vals else None

    redundancy_flags: list[dict] = []
    for a, b in pairs:
        pk = pair_key(a, b)
        k = kappa_matrix.get(pk)
        if k is not None and k >= KAPPA_REDUNDANCY_FLAG:
            explained = PARITY_EXPLAINED_KAPPA.get(frozenset({a, b}))
            redundancy_flags.append(
                {
                    "pair": pk,
                    "kappa": round(k, 4),
                    "agreement_rate": round(agreement_matrix[pk], 4)
                    if agreement_matrix[pk] is not None
                    else None,
                    "explained": explained or "unexplained",
                }
            )

    # G1 verdict
    unexplained_high_rho = [
        pk
        for pk, v in rho_matrix.items()
        if v is not None
        and v > RHO_FAIL_PAIR
        and frozenset(pk.split("-")) not in EXPLAINED_HIGH_RHO
    ]
    if unexplained_high_rho or (mean_rho is not None and mean_rho > RHO_FAIL_MEAN):
        g1 = "FAIL"
    elif mean_rho is not None and mean_rho > RHO_CONDITIONAL_MEAN:
        g1 = "CONDITIONAL"
    else:
        g1 = "PASS"

    return {
        "n_dates": n_dates,
        "kappa_matrix": kappa_matrix,
        "rho_matrix": rho_matrix,
        "agreement_matrix": agreement_matrix,
        "mean_abs_rho": mean_rho,
        "redundancy_flags": redundancy_flags,
        "unexplained_high_rho_pairs": unexplained_high_rho,
        "verdict_g1": g1,
    }


def format_matrix(title: str, matrix: dict[str, float | None], order: tuple[str, ...]) -> list[str]:
    lines = [title, ""]
    header = "| Pair | " + " | ".join(order) + " |"
    sep = "|------|" + "|".join(["------"] * len(order)) + "|"
    lines.extend([header, sep])
    for a in order:
        cells = []
        for b in order:
            if a == b:
                cells.append("—")
            else:
                v = matrix.get(pair_key(a, b))
                cells.append(f"{v:.4f}" if v is not None else "n/a")
        lines.append(f"| {a} | " + " | ".join(cells) + " |")
    return lines


if __name__ == "__main__":
    result = run(ROOT / "data" / "umsm.sqlite")
    print(json.dumps({k: v for k, v in result.items() if k not in ("kappa_matrix", "rho_matrix", "agreement_matrix")}, indent=2))
    print("mean_abs_rho", result["mean_abs_rho"])
    print("verdict_g1", result["verdict_g1"])
