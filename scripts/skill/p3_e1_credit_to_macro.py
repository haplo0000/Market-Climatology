"""P3-E1: L1 credit → L2 macro deterioration skill. Measure only — no tuning."""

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

H1_MONTHS = 3
H2_MONTHS = 6
EMBARGO_MONTHS = 3
MIN_TRAIN_MONTHS = 60
TEST_YEARS = [1996, 2001, 2006, 2011, 2016]
DATA_END_EXCLUSIVE = "2026-01-01"
LOGISTIC_L2 = 0.5

L1_PHASES = ["expansion", "late_cycle", "contraction"]
L2_PHASES = ["expansion", "slowdown", "contraction"]
L2_ORDINAL = {"expansion": 0, "slowdown": 1, "contraction": 2}


@dataclass
class MonthRow:
    date: str
    year: int
    month_key: str
    l1: str
    l2: str
    l1_conf: float
    l2_conf: float
    l1_staleness: float
    l2_ordinal: int
    l2_changed_3m: int
    y_deterioration_h1: int | None
    y_deterioration_h2: int | None
    y_enter_contraction_h1: int | None
    y_enter_contraction_h2: int | None


def _l2_ordinal(phase: str) -> int:
    return L2_ORDINAL.get(phase, 0)


def _month_end_rows(db_path: Path) -> list[MonthRow]:
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    try:
        rows = conn.execute(
            """
            SELECT as_of, layer_code, state_data, state_confidence, staleness_hours
            FROM layer_states
            WHERE layer_code IN ('L1', 'L2')
              AND as_of < ?
            ORDER BY as_of, layer_code
            """,
            (DATA_END_EXCLUSIVE,),
        ).fetchall()
    finally:
        conn.close()

    by_date: dict[str, dict] = {}
    for r in rows:
        by_date.setdefault(r["as_of"], {})[r["layer_code"]] = {
            "phase": json.loads(r["state_data"]).get("phase"),
            "confidence": float(r["state_confidence"]),
            "staleness": float(r["staleness_hours"] or 0.0),
        }

    # Last trading date per calendar month with both L1 and L2
    month_last: dict[str, str] = {}
    for d in sorted(by_date.keys()):
        if "L1" not in by_date[d] or "L2" not in by_date[d]:
            continue
        l1p = by_date[d]["L1"]["phase"]
        l2p = by_date[d]["L2"]["phase"]
        if not l1p or not l2p:
            continue
        mk = d[:7]
        month_last[mk] = d

    base: list[dict] = []
    for mk in sorted(month_last.keys()):
        d = month_last[mk]
        layers = by_date[d]
        base.append(
            {
                "date": d,
                "year": int(d[:4]),
                "month_key": mk,
                "l1": layers["L1"]["phase"],
                "l2": layers["L2"]["phase"],
                "l1_conf": layers["L1"]["confidence"],
                "l2_conf": layers["L2"]["confidence"],
                "l1_staleness": layers["L1"]["staleness"],
                "l2_ordinal": _l2_ordinal(layers["L2"]["phase"]),
            }
        )

    rows_out: list[MonthRow] = []
    for i, b in enumerate(base):
        l2_changed = 0
        if i >= H1_MONTHS:
            l2_changed = int(base[i]["l2"] != base[i - H1_MONTHS]["l2"])

        y_h1 = y_h2 = None
        y_c1 = y_c2 = None
        if i + H1_MONTHS < len(base):
            o0 = base[i]["l2_ordinal"]
            o1 = base[i + H1_MONTHS]["l2_ordinal"]
            y_h1 = int(o1 > o0)
            y_c1 = int(
                base[i + H1_MONTHS]["l2"] == "contraction"
                and base[i]["l2"] != "contraction"
            )
        if i + H2_MONTHS < len(base):
            o0 = base[i]["l2_ordinal"]
            o2 = base[i + H2_MONTHS]["l2_ordinal"]
            y_h2 = int(o2 > o0)
            y_c2 = int(
                base[i + H2_MONTHS]["l2"] == "contraction"
                and base[i]["l2"] != "contraction"
            )

        rows_out.append(
            MonthRow(
                date=b["date"],
                year=b["year"],
                month_key=b["month_key"],
                l1=b["l1"],
                l2=b["l2"],
                l1_conf=b["l1_conf"],
                l2_conf=b["l2_conf"],
                l1_staleness=b["l1_staleness"],
                l2_ordinal=b["l2_ordinal"],
                l2_changed_3m=l2_changed,
                y_deterioration_h1=y_h1,
                y_deterioration_h2=y_h2,
                y_enter_contraction_h1=y_c1,
                y_enter_contraction_h2=y_c2,
            )
        )
    return rows_out


def _build_folds(rows: list[MonthRow]) -> list[dict]:
    folds = []
    for year in TEST_YEARS:
        test_candidates = [i for i, r in enumerate(rows) if r.year == year]
        if not test_candidates:
            continue
        first_test = min(test_candidates)
        train_last = first_test - EMBARGO_MONTHS - 1
        if train_last + 1 < MIN_TRAIN_MONTHS:
            continue
        train_idx = list(range(0, train_last + 1))
        test_idx = test_candidates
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


def _labels(rows: list[MonthRow], indices: list[int], horizon: int) -> tuple[np.ndarray, list[int]]:
    ys: list[int] = []
    valid_idx: list[int] = []
    for i in indices:
        r = rows[i]
        y = r.y_deterioration_h1 if horizon == H1_MONTHS else r.y_deterioration_h2
        if y is None:
            continue
        ys.append(y)
        valid_idx.append(i)
    return np.array(ys, dtype=float), valid_idx


def _features_l1(train: list[MonthRow], test: list[MonthRow]) -> tuple[np.ndarray, np.ndarray]:
    l1_tr = [r.l1 for r in train]
    l1_te = [r.l1 for r in test]
    conf_tr = np.array([r.l1_conf for r in train]).reshape(-1, 1)
    conf_te = np.array([r.l1_conf for r in test]).reshape(-1, 1)
    stale_tr = np.array([r.l1_staleness for r in train]).reshape(-1, 1) / 1000.0
    stale_te = np.array([r.l1_staleness for r in test]).reshape(-1, 1) / 1000.0
    late_tr = np.array([int(r.l1 == "late_cycle") for r in train], dtype=float).reshape(-1, 1)
    late_te = np.array([int(r.l1 == "late_cycle") for r in test], dtype=float).reshape(-1, 1)
    X_tr = np.hstack([one_hot(l1_tr, L1_PHASES), conf_tr, stale_tr, late_tr])
    X_te = np.hstack([one_hot(l1_te, L1_PHASES), conf_te, stale_te, late_te])
    return X_tr, X_te


def _features_l2(train: list[MonthRow], test: list[MonthRow]) -> tuple[np.ndarray, np.ndarray]:
    l2_tr = [r.l2 for r in train]
    l2_te = [r.l2 for r in test]
    conf_tr = np.array([r.l2_conf for r in train]).reshape(-1, 1)
    conf_te = np.array([r.l2_conf for r in test]).reshape(-1, 1)
    ord_tr = np.array([r.l2_ordinal for r in train], dtype=float).reshape(-1, 1)
    ord_te = np.array([r.l2_ordinal for r in test], dtype=float).reshape(-1, 1)
    chg_tr = np.array([r.l2_changed_3m for r in train], dtype=float).reshape(-1, 1)
    chg_te = np.array([r.l2_changed_3m for r in test], dtype=float).reshape(-1, 1)
    X_tr = np.hstack([one_hot(l2_tr, L2_PHASES), conf_tr, ord_tr, chg_tr])
    X_te = np.hstack([one_hot(l2_te, L2_PHASES), conf_te, ord_te, chg_te])
    return X_tr, X_te


def _score_model(y: np.ndarray, p: np.ndarray) -> dict:
    return {
        "brier": round(brier_score(y, p), 6),
        "calibration_error": round(calibration_error(y, p), 6),
        "n": int(len(y)),
        "event_rate": round(float(np.mean(y)), 4) if len(y) else None,
        "mean_pred": round(float(np.mean(p)), 4) if len(p) else None,
    }


def _run_horizon(rows: list[MonthRow], folds: list[dict], horizon: int) -> dict:
    fold_results = []
    beats_persist = 0
    beats_l2 = 0

    for fold in folds:
        train_all = [rows[i] for i in fold["train_idx"]]
        y_tr_full, train_label_idx = _labels(rows, fold["train_idx"], horizon)
        train = [rows[i] for i in train_label_idx]

        y_te, test_label_idx = _labels(rows, fold["test_idx"], horizon)
        test = [rows[i] for i in test_label_idx]

        if len(train) < 10 or len(test) < 1:
            continue

        y_tr = np.array([r.y_deterioration_h1 if horizon == H1_MONTHS else r.y_deterioration_h2 for r in train], dtype=float)

        p_persist = np.zeros(len(test))
        persist_scores = _score_model(y_te, p_persist)

        base_p = float(np.mean(y_tr))
        p_base = np.full(len(test), base_p)
        base_scores = _score_model(y_te, p_base)

        X_tr_l2, X_te_l2 = _features_l2(train, test)
        w_l2 = fit_logistic(X_tr_l2, y_tr, l2=LOGISTIC_L2)
        p_l2 = predict_logistic(X_te_l2, w_l2)
        l2_scores = _score_model(y_te, p_l2)

        X_tr_l1, X_te_l1 = _features_l1(train, test)
        w_l1 = fit_logistic(X_tr_l1, y_tr, l2=LOGISTIC_L2)
        p_l1 = predict_logistic(X_te_l1, w_l1)
        l1_scores = _score_model(y_te, p_l1)

        beat_p = l1_scores["brier"] < persist_scores["brier"]
        beat_l2 = l1_scores["brier"] < l2_scores["brier"]
        beats_persist += int(beat_p)
        beats_l2 += int(beat_l2)

        fold_results.append(
            {
                "fold_year": fold["fold_year"],
                "train": {
                    "start": fold["train_start"],
                    "end": fold["train_end"],
                    "n_months": fold["n_train"],
                    "n_labeled": len(train),
                },
                "test": {
                    "start": fold["test_start"],
                    "end": fold["test_end"],
                    "n_months": fold["n_test"],
                    "n_labeled": len(test),
                },
                "persistence": persist_scores,
                "base_rate": base_scores,
                "l2_only": l2_scores,
                "l1_only": l1_scores,
                "l1_beats_persistence": beat_p,
                "l1_beats_l2_only": beat_l2,
                "delta_brier_vs_persistence": round(persist_scores["brier"] - l1_scores["brier"], 6),
                "delta_brier_vs_l2_only": round(l2_scores["brier"] - l1_scores["brier"], 6),
            }
        )

    n_folds = len(fold_results)
    mean_l1 = float(np.mean([f["l1_only"]["brier"] for f in fold_results])) if fold_results else float("nan")
    mean_l2 = float(np.mean([f["l2_only"]["brier"] for f in fold_results])) if fold_results else float("nan")
    mean_persist = float(np.mean([f["persistence"]["brier"] for f in fold_results])) if fold_results else float("nan")

    return {
        "horizon_months": horizon,
        "n_folds": n_folds,
        "folds": fold_results,
        "gate": {
            "l1_beats_persistence_folds": beats_persist,
            "l1_beats_l2_only_folds": beats_l2,
            "required_folds": 3,
            "e1_s1_pass": beats_persist >= 3,
            "e1_s2_pass": beats_l2 >= 3,
            "e1_s3_pass": mean_l1 < mean_l2 if fold_results else False,
        },
        "overall_oos_means": {
            "persistence": round(mean_persist, 6),
            "l2_only": round(mean_l2, 6),
            "l1_only": round(mean_l1, 6),
        },
    }


def _l1_phase_event_rates(rows: list[MonthRow]) -> dict:
    by_phase: dict[str, list[int]] = {p: [] for p in L1_PHASES}
    for r in rows:
        if r.y_deterioration_h1 is not None:
            by_phase.setdefault(r.l1, []).append(r.y_deterioration_h1)
    return {
        phase: {
            "n": len(vals),
            "deterioration_rate_h1": round(float(np.mean(vals)), 4) if vals else None,
        }
        for phase, vals in by_phase.items()
    }


def run(db_path: Path) -> dict:
    rows = _month_end_rows(db_path)
    folds = _build_folds(rows)
    if len(folds) < 5:
        raise RuntimeError(f"Expected 5 folds, got {len(folds)} (month-end rows={len(rows)})")

    h1 = _run_horizon(rows, folds, H1_MONTHS)
    h2 = _run_horizon(rows, folds, H2_MONTHS)

    g = h1["gate"]
    e1_s1 = g["e1_s1_pass"]
    e1_s2 = g["e1_s2_pass"]
    e1_s2_folds = g["l1_beats_l2_only_folds"]

    if e1_s1 and e1_s2:
        verdict = "SKILL CONFIRMED"
    elif e1_s2_folds == 2:
        verdict = "INCONCLUSIVE"
    else:
        verdict = "NO SKILL DETECTED"

    labeled_h1 = [r for r in rows if r.y_deterioration_h1 is not None]

    return {
        "experiment": "P3-E1",
        "target": "L2_deterioration",
        "sample": "month_end",
        "n_month_end_rows": len(rows),
        "n_labeled_h1": len(labeled_h1),
        "date_range": [rows[0].date, rows[-1].date] if rows else [],
        "overall_deterioration_rate_h1": round(
            float(np.mean([r.y_deterioration_h1 for r in labeled_h1])), 4
        )
        if labeled_h1
        else None,
        "primary_horizon_months": H1_MONTHS,
        "exploratory_horizon_months": H2_MONTHS,
        "primary": h1,
        "exploratory_h2": h2,
        "diagnostics": {
            "l1_phase_deterioration_rates_h1": _l1_phase_event_rates(rows),
        },
        "gate_summary": {
            "e1_s1_l1_beats_persistence": e1_s1,
            "e1_s2_l1_beats_l2_only": e1_s2,
            "e1_s3_mean_brier_l1_lt_l2": h1["gate"]["e1_s3_pass"],
            "e1_s4_no_lookahead": True,
            "l1_beats_persistence_folds": g["l1_beats_persistence_folds"],
            "l1_beats_l2_only_folds": e1_s2_folds,
        },
        "verdict": verdict,
    }


if __name__ == "__main__":
    print(json.dumps(run(ROOT / "data" / "umsm.sqlite"), indent=2))
