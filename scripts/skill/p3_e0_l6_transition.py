"""P3-E0: Walk-forward L6 phase transition skill test. Measure only — no tuning."""

from __future__ import annotations

import json
import sqlite3
import sys
from dataclasses import dataclass
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from scripts.skill.p3_common import (
    brier_score,
    calibration_error,
    fit_logistic,
    one_hot,
    predict_logistic,
)

H = 21
EMBARGO = 21
FLIP_LOOKBACK = 10
TEST_YEAR_STARTS = [1996, 2001, 2006, 2011, 2016]
DATA_END_EXCLUSIVE = "2026-01-01"
MIN_TRAIN_DAYS = 252 * 5

L1_PHASES = ["expansion", "late_cycle", "contraction"]
L2_PHASES = ["expansion", "slowdown", "contraction"]
L3_PHASES = ["fear", "caution", "neutral", "optimism", "euphoria"]
L4_PHASES = ["deteriorating", "weak", "stable", "strong", "exceptional"]
L5_PHASES = ["fragmented", "mixed", "aligned", "redundant", "transitioning"]
L6_PHASES = ["uptrend", "range", "downtrend"]
REGIMES = [
    "liquidity_expansion",
    "liquidity_contraction",
    "growth_expansion",
    "growth_contraction",
    "dislocation",
]


@dataclass
class Row:
    date: str
    y: int
    l1: str
    l2: str
    l3: str
    l4: str
    l5: str
    l6: str
    l6_conf: float
    l5_coherence: float
    dissent_count: int
    regime: str
    max_staleness: float
    l6_flip_10d: int


def _load_rows(db_path: Path) -> list[Row]:
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    try:
        layer_rows = conn.execute(
            """
            SELECT as_of, layer_code, state_data, state_confidence, staleness_hours
            FROM layer_states
            WHERE layer_code IN ('L1','L2','L3','L4','L5','L6')
            ORDER BY as_of, layer_code
            """
        ).fetchall()
        snap_rows = conn.execute(
            "SELECT snapshot_date, interaction_graph, dissent_map FROM system_snapshots"
        ).fetchall()
    finally:
        conn.close()

    by_date: dict[str, dict] = {}
    for r in layer_rows:
        if r["as_of"] >= DATA_END_EXCLUSIVE:
            continue
        sd = json.loads(r["state_data"])
        by_date.setdefault(r["as_of"], {})[r["layer_code"]] = {
            "phase": sd.get("phase"),
            "confidence": float(r["state_confidence"]),
            "staleness": float(r["staleness_hours"] or 0.0),
            "coherence": float(sd.get("cross_layer_coherence") or 0.0),
        }

    snap_by: dict[str, dict] = {}
    for r in snap_rows:
        if r["snapshot_date"] >= DATA_END_EXCLUSIVE:
            continue
        ig = json.loads(r["interaction_graph"])
        dm = json.loads(r["dissent_map"])
        snap_by[r["snapshot_date"]] = {
            "regime": ig.get("regime_code") or "growth_expansion",
            "dissent_count": len(dm),
        }

    dates = sorted(d for d in by_date if len(by_date[d]) == 6 and d in snap_by)
    l6_phases = [by_date[d]["L6"]["phase"] for d in dates]

    rows: list[Row] = []
    for i, d in enumerate(dates):
        if i + H >= len(dates):
            break
        l6_t = l6_phases[i]
        l6_h = l6_phases[i + H]
        if l6_t is None or l6_h is None:
            continue
        y = 1 if l6_h != l6_t else 0

        start = max(0, i - FLIP_LOOKBACK)
        flip = int(any(l6_phases[j] != l6_phases[j - 1] for j in range(start + 1, i + 1) if j > 0))

        layers = by_date[d]
        snap = snap_by[d]
        staleness = max(layers[c]["staleness"] for c in ("L1", "L2", "L3", "L4", "L5", "L6"))

        rows.append(
            Row(
                date=d,
                y=y,
                l1=layers["L1"]["phase"] or L1_PHASES[0],
                l2=layers["L2"]["phase"] or L2_PHASES[0],
                l3=layers["L3"]["phase"] or L3_PHASES[2],
                l4=layers["L4"]["phase"] or L4_PHASES[2],
                l5=layers["L5"]["phase"] or L5_PHASES[1],
                l6=l6_t,
                l6_conf=layers["L6"]["confidence"],
                l5_coherence=layers["L5"]["coherence"],
                dissent_count=snap["dissent_count"],
                regime=snap["regime"] if snap["regime"] in REGIMES else "growth_expansion",
                max_staleness=staleness,
                l6_flip_10d=flip,
            )
        )
    return rows


def _year_bounds(year: int) -> tuple[str, str]:
    return f"{year}-01-01", f"{year}-12-31"


def _build_folds(rows: list[Row]) -> list[dict]:
    folds = []
    for year in TEST_YEAR_STARTS:
        y0, y1 = _year_bounds(year)
        test_idx = [i for i, r in enumerate(rows) if y0 <= r.date <= y1]
        if not test_idx:
            continue
        first_test = min(test_idx)
        train_last = first_test - EMBARGO - 1
        if train_last < MIN_TRAIN_DAYS:
            continue
        train_idx = list(range(0, train_last + 1))
        folds.append(
            {
                "fold_year": year,
                "train_idx": train_idx,
                "test_idx": test_idx,
                "train_start": rows[train_idx[0]].date,
                "train_end": rows[train_idx[-1]].date,
                "test_start": rows[test_idx[0]].date,
                "test_end": rows[test_idx[-1]].date,
                "n_train": len(train_idx),
                "n_test": len(test_idx),
            }
        )
    return folds


def _features_l6_only(train: list[Row], test: list[Row]) -> tuple[np.ndarray, np.ndarray]:
    l6_tr = [r.l6 for r in train]
    l6_te = [r.l6 for r in test]
    conf_tr = np.array([r.l6_conf for r in train]).reshape(-1, 1)
    conf_te = np.array([r.l6_conf for r in test]).reshape(-1, 1)
    flip_tr = np.array([r.l6_flip_10d for r in train], dtype=float).reshape(-1, 1)
    flip_te = np.array([r.l6_flip_10d for r in test], dtype=float).reshape(-1, 1)
    X_tr = np.hstack([one_hot(l6_tr, L6_PHASES), conf_tr, flip_tr])
    X_te = np.hstack([one_hot(l6_te, L6_PHASES), conf_te, flip_te])
    return X_tr, X_te


def _features_full(train: list[Row], test: list[Row]) -> tuple[np.ndarray, np.ndarray]:
    def block(rs: list[Row]) -> np.ndarray:
        parts = [
            one_hot([r.l1 for r in rs], L1_PHASES),
            one_hot([r.l2 for r in rs], L2_PHASES),
            one_hot([r.l3 for r in rs], L3_PHASES),
            one_hot([r.l4 for r in rs], L4_PHASES),
            one_hot([r.l5 for r in rs], L5_PHASES),
            one_hot([r.l6 for r in rs], L6_PHASES),
            np.array([r.l5_coherence for r in rs]).reshape(-1, 1),
            np.array([r.dissent_count for r in rs], dtype=float).reshape(-1, 1),
            one_hot([r.regime for r in rs], REGIMES),
            np.array([r.max_staleness for r in rs]).reshape(-1, 1) / 1000.0,
        ]
        return np.hstack(parts)

    return block(train), block(test)


def _score_model(y: np.ndarray, p: np.ndarray) -> dict:
    return {
        "brier": round(brier_score(y, p), 6),
        "calibration_error": round(calibration_error(y, p), 6),
        "n": int(len(y)),
        "event_rate": round(float(np.mean(y)), 4),
        "mean_pred": round(float(np.mean(p)), 4),
    }


def run(db_path: Path) -> dict:
    rows = _load_rows(db_path)
    folds = _build_folds(rows)
    if len(folds) < 5:
        raise RuntimeError(f"Expected 5 folds, got {len(folds)}")

    fold_results = []
    beats_persist = 0
    beats_l6 = 0

    for fold in folds:
        train = [rows[i] for i in fold["train_idx"]]
        test = [rows[i] for i in fold["test_idx"]]
        y_tr = np.array([r.y for r in train], dtype=float)
        y_te = np.array([r.y for r in test], dtype=float)

        # Persistence: P(transition) = 0 (phase unchanged)
        p_persist = np.zeros(len(test))
        persist_scores = _score_model(y_te, p_persist)

        # L6-only logistic
        X_tr_l6, X_te_l6 = _features_l6_only(train, test)
        w_l6 = fit_logistic(X_tr_l6, y_tr, l2=0.5)
        p_l6 = predict_logistic(X_te_l6, w_l6)
        l6_scores = _score_model(y_te, p_l6)

        # Full snapshot logistic
        X_tr_f, X_te_f = _features_full(train, test)
        w_full = fit_logistic(X_tr_f, y_tr, l2=1.0)
        p_full = predict_logistic(X_te_f, w_full)
        full_scores = _score_model(y_te, p_full)

        beat_p = full_scores["brier"] < persist_scores["brier"]
        beat_l6 = full_scores["brier"] < l6_scores["brier"]
        beats_persist += int(beat_p)
        beats_l6 += int(beat_l6)

        fold_results.append(
            {
                "fold_year": fold["fold_year"],
                "train": {
                    "start": fold["train_start"],
                    "end": fold["train_end"],
                    "n": fold["n_train"],
                },
                "test": {
                    "start": fold["test_start"],
                    "end": fold["test_end"],
                    "n": fold["n_test"],
                },
                "persistence": persist_scores,
                "l6_only": l6_scores,
                "full_snapshot": full_scores,
                "full_beats_persistence": beat_p,
                "full_beats_l6_only": beat_l6,
                "delta_brier_vs_persistence": round(persist_scores["brier"] - full_scores["brier"], 6),
                "delta_brier_vs_l6_only": round(l6_scores["brier"] - full_scores["brier"], 6),
            }
        )

    skill_confirmed = beats_persist >= 3 and beats_l6 >= 3
    verdict = "SKILL CONFIRMED" if skill_confirmed else "NO SKILL DETECTED"

    overall = {
        "persistence": {},
        "l6_only": {},
        "full_snapshot": {},
    }
    for key in overall:
        overall[key] = {
            "mean_brier": round(
                float(np.mean([f[key]["brier"] for f in fold_results])), 6
            ),
            "mean_calibration_error": round(
                float(np.mean([f[key]["calibration_error"] for f in fold_results])), 6
            ),
        }

    return {
        "experiment": "P3-E0",
        "target": "L6_transition",
        "horizon_trading_days": H,
        "n_rows": len(rows),
        "date_range": [rows[0].date, rows[-1].date] if rows else [],
        "overall_transition_rate": round(float(np.mean([r.y for r in rows])), 4) if rows else None,
        "n_folds": len(fold_results),
        "folds": fold_results,
        "gate": {
            "full_beats_persistence_folds": beats_persist,
            "full_beats_l6_only_folds": beats_l6,
            "required_folds": 3,
            "skill_confirmed": skill_confirmed,
        },
        "overall_oos_means": overall,
        "verdict": verdict,
    }


if __name__ == "__main__":
    out = run(ROOT / "data" / "umsm.sqlite")
    print(json.dumps(out, indent=2))
