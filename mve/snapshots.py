"""Materialize daily snapshots from layer states."""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Any

import yaml


def load_config(config_path: str | Path) -> dict[str, Any]:
    with open(config_path, encoding="utf-8") as f:
        return yaml.safe_load(f)


def build_snapshots(conn: sqlite3.Connection) -> int:
    conn.execute("DELETE FROM snapshots")
    conn.execute(
        """
        INSERT INTO snapshots (
            observation_date, l1_phase, l2_phase, l6_phase,
            l1_staleness_hours, l2_staleness_hours, l6_staleness_hours
        )
        SELECT
            p.observation_date,
            l1.phase,
            l2.phase,
            l6.phase,
            l1.staleness_hours,
            l2.staleness_hours,
            l6.staleness_hours
        FROM (
            SELECT DISTINCT observation_date FROM daily_states
        ) p
        JOIN daily_states l1 ON l1.observation_date = p.observation_date AND l1.layer = 'L1'
        JOIN daily_states l2 ON l2.observation_date = p.observation_date AND l2.layer = 'L2'
        JOIN daily_states l6 ON l6.observation_date = p.observation_date AND l6.layer = 'L6'
        ORDER BY p.observation_date
        """
    )
    conn.commit()
    row = conn.execute("SELECT COUNT(*) AS c FROM snapshots").fetchone()
    return int(row["c"])


if __name__ == "__main__":
    from db import connect

    root = Path(__file__).resolve().parent
    cfg = load_config(root / "config.yaml")
    c = connect(cfg["paths"]["sqlite_db"])
    n = build_snapshots(c)
    print(f"Built {n} snapshots.")
