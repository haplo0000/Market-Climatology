"""SQLite helpers for MVE."""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Any


SCHEMA = """
CREATE TABLE IF NOT EXISTS observations (
    series_key TEXT NOT NULL,
    fred_id TEXT,
    observation_date TEXT NOT NULL,
    release_date TEXT NOT NULL,
    value REAL NOT NULL,
    PRIMARY KEY (series_key, observation_date)
);

CREATE TABLE IF NOT EXISTS prices (
    observation_date TEXT PRIMARY KEY,
    open REAL,
    high REAL,
    low REAL,
    close REAL,
    volume REAL,
    release_date TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS daily_states (
    observation_date TEXT NOT NULL,
    layer TEXT NOT NULL,
    phase TEXT NOT NULL,
    confidence REAL NOT NULL,
    staleness_hours REAL NOT NULL,
    inputs_json TEXT,
    PRIMARY KEY (observation_date, layer)
);

CREATE TABLE IF NOT EXISTS snapshots (
    observation_date TEXT PRIMARY KEY,
    l1_phase TEXT NOT NULL,
    l2_phase TEXT NOT NULL,
    l6_phase TEXT NOT NULL,
    l1_staleness_hours REAL,
    l2_staleness_hours REAL,
    l6_staleness_hours REAL
);

CREATE TABLE IF NOT EXISTS transition_episodes (
    episode_id INTEGER PRIMARY KEY AUTOINCREMENT,
    edge_key TEXT NOT NULL,
    onset_date TEXT NOT NULL,
    source_phase TEXT NOT NULL,
    target_phase_at_onset TEXT NOT NULL,
    split TEXT NOT NULL,
    model_hit INTEGER NOT NULL,
    persistence_hit INTEGER NOT NULL,
    window_start TEXT NOT NULL,
    window_end TEXT NOT NULL
);

CREATE INDEX IF NOT EXISTS idx_obs_series_date ON observations(series_key, observation_date);
CREATE INDEX IF NOT EXISTS idx_daily_states_date ON daily_states(observation_date);
CREATE INDEX IF NOT EXISTS idx_episodes_edge ON transition_episodes(edge_key, split);

CREATE TABLE IF NOT EXISTS quarterly_units (
    unit_id INTEGER PRIMARY KEY AUTOINCREMENT,
    anchor_date TEXT NOT NULL,
    quarter_period TEXT NOT NULL,
    calendar_year INTEGER NOT NULL,
    split TEXT NOT NULL,
    l1_phase TEXT NOT NULL,
    l2_phase_at_anchor TEXT NOT NULL,
    l1_stress INTEGER NOT NULL,
    model_hit INTEGER NOT NULL,
    persistence_hit INTEGER NOT NULL,
    window_start TEXT NOT NULL,
    window_end TEXT NOT NULL,
    UNIQUE(anchor_date)
);

CREATE INDEX IF NOT EXISTS idx_quarterly_split ON quarterly_units(split, l1_stress);
"""


def connect(db_path: str | Path) -> sqlite3.Connection:
    path = Path(db_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path)
    conn.row_factory = sqlite3.Row
    conn.executescript(SCHEMA)
    return conn


def upsert_observations(conn: sqlite3.Connection, rows: list[tuple[Any, ...]]) -> int:
    conn.executemany(
        """
        INSERT INTO observations (series_key, fred_id, observation_date, release_date, value)
        VALUES (?, ?, ?, ?, ?)
        ON CONFLICT(series_key, observation_date) DO UPDATE SET
            release_date = excluded.release_date,
            value = excluded.value
        """,
        rows,
    )
    conn.commit()
    return len(rows)


def upsert_prices(conn: sqlite3.Connection, rows: list[tuple[Any, ...]]) -> int:
    conn.executemany(
        """
        INSERT INTO prices (observation_date, open, high, low, close, volume, release_date)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(observation_date) DO UPDATE SET
            open = excluded.open,
            high = excluded.high,
            low = excluded.low,
            close = excluded.close,
            volume = excluded.volume,
            release_date = excluded.release_date
        """,
        rows,
    )
    conn.commit()
    return len(rows)
