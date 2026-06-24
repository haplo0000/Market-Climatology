"""Quarter-end L1→L2 units for MVE 1.3."""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Any

import pandas as pd
import yaml


def load_config(config_path: str | Path) -> dict[str, Any]:
    with open(config_path, encoding="utf-8") as f:
        return yaml.safe_load(f)


def _split_for_date(anchor: str, cfg: dict[str, Any]) -> str:
    if anchor <= cfg["meta"]["train_end"]:
        return "train"
    if anchor >= cfg["meta"]["holdout_start"]:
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


def _quarter_end_index(series: pd.Series) -> pd.DatetimeIndex:
    df = series.to_frame("phase")
    df["period"] = df.index.to_period("Q")
    return pd.DatetimeIndex([group.index.max() for _, group in df.groupby("period")])


def _last_trading_day_in_quarter(calendar: pd.DatetimeIndex, period: pd.Period) -> pd.Timestamp | None:
    mask = calendar.to_period("Q") == period
    subset = calendar[mask]
    if len(subset) == 0:
        return None
    return pd.Timestamp(subset.max())


def _phase_on_date(series: pd.Series, dt: pd.Timestamp) -> str | None:
    subset = series.loc[:dt]
    if subset.empty:
        return None
    return str(subset.iloc[-1])


def _score_quarter_unit(
    anchor: pd.Timestamp,
    l1_series: pd.Series,
    l2_series: pd.Series,
    calendar: pd.DatetimeIndex,
    forward_quarters: int,
    l1_triggers: set[str],
    l2_targets: set[str],
) -> dict[str, Any] | None:
    l1_phase = _phase_on_date(l1_series, anchor)
    l2_at_anchor = _phase_on_date(l2_series, anchor)
    if l1_phase is None or l2_at_anchor is None:
        return None

    end_period = anchor.to_period("Q") + forward_quarters
    window_end = _last_trading_day_in_quarter(calendar, end_period)
    if window_end is None:
        return None

    window_start = anchor + pd.Timedelta(days=1)
    if window_start > window_end:
        return None

    window = l2_series.loc[window_start:window_end]
    model_hit = int(any(p in l2_targets for p in window.values)) if len(window) else 0
    l2_end = _phase_on_date(l2_series, window_end)
    persistence_hit = int(l2_end == l2_at_anchor) if l2_end is not None else 0

    return {
        "anchor_date": anchor.strftime("%Y-%m-%d"),
        "quarter_period": str(anchor.to_period("Q")),
        "calendar_year": int(anchor.year),
        "l1_phase": l1_phase,
        "l2_phase_at_anchor": l2_at_anchor,
        "l1_stress": int(l1_phase in l1_triggers),
        "model_hit": model_hit,
        "persistence_hit": persistence_hit,
        "window_start": window_start.strftime("%Y-%m-%d"),
        "window_end": window_end.strftime("%Y-%m-%d"),
    }


def run_quarterly_units(conn: sqlite3.Connection, config_path: str | Path) -> pd.DataFrame:
    cfg = load_config(config_path)
    qcfg = cfg["quarterly"]
    forward_q = int(qcfg["forward_quarters"])
    l1_triggers = set(qcfg["l1_stress_triggers"])
    l2_targets = set(qcfg["l2_target_states"])

    l1 = _load_phase_series(conn, "L1")
    l2 = _load_phase_series(conn, "L2")
    calendar = l1.index
    quarter_ends = _quarter_end_index(l1)

    backfill = cfg["meta"]["backfill_start"]
    quarter_ends = quarter_ends[quarter_ends >= pd.Timestamp(backfill)]

    records: list[dict[str, Any]] = []
    for anchor in quarter_ends:
        scored = _score_quarter_unit(
            pd.Timestamp(anchor),
            l1,
            l2,
            calendar,
            forward_q,
            l1_triggers,
            l2_targets,
        )
        if not scored:
            continue
        scored["split"] = _split_for_date(scored["anchor_date"], cfg)
        records.append(scored)

    conn.execute("DELETE FROM quarterly_units")
    conn.executemany(
        """
        INSERT INTO quarterly_units (
            anchor_date, quarter_period, calendar_year, split,
            l1_phase, l2_phase_at_anchor, l1_stress,
            model_hit, persistence_hit, window_start, window_end
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        [
            (
                r["anchor_date"],
                r["quarter_period"],
                r["calendar_year"],
                r["split"],
                r["l1_phase"],
                r["l2_phase_at_anchor"],
                r["l1_stress"],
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


def load_quarterly_df(conn: sqlite3.Connection) -> pd.DataFrame:
    return pd.read_sql_query("SELECT * FROM quarterly_units ORDER BY anchor_date", conn)


def summarize_stress_quarters(df: pd.DataFrame) -> pd.DataFrame:
    stress = df[df["l1_stress"] == 1].copy()
    rows = []
    for split in ("train", "holdout"):
        sub = stress[stress["split"] == split]
        n = len(sub)
        rows.append(
            {
                "split": split,
                "n": n,
                "model_hit_rate": float(sub["model_hit"].mean()) if n else 0.0,
                "persistence_hit_rate": float(sub["persistence_hit"].mean()) if n else 0.0,
                "lift": float(sub["model_hit"].mean() - sub["persistence_hit"].mean()) if n else 0.0,
            }
        )
    return pd.DataFrame(rows)


if __name__ == "__main__":
    from db import connect

    root = Path(__file__).resolve().parent
    cfg = load_config(root / "config.yaml")
    c = connect(cfg["paths"]["sqlite_db"])
    df = run_quarterly_units(c, root / "config.yaml")
    print(f"Scored {len(df)} quarter-end units.")
    print(summarize_stress_quarters(df))
