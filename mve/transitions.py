"""Detect transition episodes and score model vs persistence (no partial credit)."""

from __future__ import annotations

import sqlite3
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

import pandas as pd
import yaml


def load_config(config_path: str | Path) -> dict[str, Any]:
    with open(config_path, encoding="utf-8") as f:
        return yaml.safe_load(f)


def _split_for_date(onset: str, cfg: dict[str, Any]) -> str:
    if onset <= cfg["meta"]["train_end"]:
        return "train"
    if onset >= cfg["meta"]["holdout_start"]:
        return "holdout"
    return "gap"


def _load_phase_series(conn: sqlite3.Connection, layer: str) -> pd.Series:
    col = {"L1": "l1_phase", "L2": "l2_phase", "L6": "l6_phase"}[layer]
    df = pd.read_sql_query(
        f"SELECT observation_date, {col} AS phase FROM snapshots ORDER BY observation_date",
        conn,
        index_col="observation_date",
        parse_dates=["observation_date"],
    )
    return df["phase"]


def _detect_onsets(series: pd.Series, trigger_states: set[str]) -> list[tuple[pd.Timestamp, str]]:
    onsets: list[tuple[pd.Timestamp, str]] = []
    prev = None
    for dt, val in series.items():
        in_trigger = val in trigger_states
        was_trigger = prev in trigger_states if prev is not None else False
        if in_trigger and not was_trigger:
            onsets.append((pd.Timestamp(dt), val))
        prev = val
    return onsets


def _phase_on_date(series: pd.Series, dt: pd.Timestamp) -> str | None:
    if series.empty:
        return None
    subset = series.loc[:dt]
    if subset.empty:
        return None
    return str(subset.iloc[-1])


def _score_episode(
    source_onset: pd.Timestamp,
    source_phase: str,
    target_series: pd.Series,
    target_states: set[str],
    lag_min: int,
    lag_max: int,
) -> tuple[int, int, str, str]:
    """Returns model_hit, persistence_hit, window_start, window_end (0/1 only)."""
    target_at_onset = _phase_on_date(target_series, source_onset)
    if target_at_onset is None:
        return 0, 0, "", ""

    w_start = source_onset + timedelta(days=lag_min)
    w_end = source_onset + timedelta(days=lag_max)

    window = target_series.loc[w_start:w_end]
    model_hit = int(any(p in target_states for p in window.values))

    end_phase = _phase_on_date(target_series, w_end)
    persistence_hit = int(end_phase == target_at_onset) if end_phase is not None else 0

    return model_hit, persistence_hit, w_start.strftime("%Y-%m-%d"), w_end.strftime("%Y-%m-%d")


def run_transitions(conn: sqlite3.Connection, config_path: str | Path) -> pd.DataFrame:
    cfg = load_config(config_path)
    conn.execute("DELETE FROM transition_episodes")

    series = {
        "L1": _load_phase_series(conn, "L1"),
        "L2": _load_phase_series(conn, "L2"),
        "L6": _load_phase_series(conn, "L6"),
    }

    records: list[dict[str, Any]] = []

    for edge_key, edge in cfg["transitions"].items():
        src = edge["source_layer"]
        tgt = edge["target_layer"]
        triggers = set(edge["source_triggers"])
        targets = set(edge["target_states"])
        lag_min = int(edge["lag_min_days"])
        lag_max = int(edge["lag_max_days"])

        onsets = _detect_onsets(series[src], triggers)
        for onset_dt, src_phase in onsets:
            model_hit, pers_hit, ws, we = _score_episode(
                onset_dt,
                src_phase,
                series[tgt],
                targets,
                lag_min,
                lag_max,
            )
            if not ws:
                continue
            onset_str = onset_dt.strftime("%Y-%m-%d")
            tgt_onset = _phase_on_date(series[tgt], onset_dt)
            records.append(
                {
                    "edge_key": edge_key,
                    "onset_date": onset_str,
                    "source_phase": src_phase,
                    "target_phase_at_onset": tgt_onset,
                    "split": _split_for_date(onset_str, cfg),
                    "model_hit": model_hit,
                    "persistence_hit": pers_hit,
                    "window_start": ws,
                    "window_end": we,
                }
            )

    conn.executemany(
        """
        INSERT INTO transition_episodes (
            edge_key, onset_date, source_phase, target_phase_at_onset, split,
            model_hit, persistence_hit, window_start, window_end
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        [
            (
                r["edge_key"],
                r["onset_date"],
                r["source_phase"],
                r["target_phase_at_onset"],
                r["split"],
                r["model_hit"],
                r["persistence_hit"],
                r["window_start"],
                r["window_end"],
            )
            for r in records
        ],
    )
    conn.commit()
    return pd.DataFrame(records)


def summarize_edges(conn: sqlite3.Connection) -> pd.DataFrame:
    df = pd.read_sql_query(
        """
        SELECT edge_key, split,
               COUNT(*) AS n,
               AVG(model_hit) AS model_hit_rate,
               AVG(persistence_hit) AS persistence_hit_rate
        FROM transition_episodes
        GROUP BY edge_key, split
        ORDER BY edge_key, split
        """,
        conn,
    )
    df["lift_vs_persistence"] = df["model_hit_rate"] - df["persistence_hit_rate"]
    return df


def redundancy_matrix(conn: sqlite3.Connection, config_path: str | Path) -> tuple[pd.DataFrame, float]:
    from states import build_state_matrix

    wide = build_state_matrix(conn, config_path)
    cols = ["L1_n", "L2_n", "L6_n"]
    mat = wide[cols].corr()
    mat.index = ["L1", "L2", "L6"]
    mat.columns = ["L1", "L2", "L6"]
    rho = mat.values
    n = len(cols)
    off_diag = [abs(rho[i, j]) for i in range(n) for j in range(n) if i != j]
    mean_abs_rho = float(sum(off_diag) / len(off_diag)) if off_diag else 0.0
    return mat, mean_abs_rho


if __name__ == "__main__":
    from db import connect

    root = Path(__file__).resolve().parent
    cfg = load_config(root / "config.yaml")
    c = connect(cfg["paths"]["sqlite_db"])
    df = run_transitions(c, root / "config.yaml")
    print(f"Scored {len(df)} episodes.")
    print(summarize_edges(c))
