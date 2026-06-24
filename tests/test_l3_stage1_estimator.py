"""L3 Stage 1 estimator tests."""

from __future__ import annotations

import sqlite3

import pytest

from umsm.config import load_layers_config
from umsm.layers.l3 import estimate_l3


@pytest.fixture
def conn() -> sqlite3.Connection:
    c = sqlite3.connect(":memory:")
    c.row_factory = sqlite3.Row
    c.execute(
        """
        CREATE TABLE observations (
            series_id TEXT NOT NULL,
            observation_date TEXT NOT NULL,
            release_date TEXT NOT NULL,
            value REAL NOT NULL
        )
        """
    )
    return c


def _obs(conn, series_id: str, obs_date: str, value: float, release: str | None = None) -> None:
    conn.execute(
        "INSERT INTO observations (series_id, observation_date, release_date, value) VALUES (?,?,?,?)",
        (series_id, obs_date, release or obs_date, value),
    )
    conn.commit()


@pytest.fixture
def cfg():
    return {"l3": load_layers_config()["l3"], "meta": {}}


def test_fear_phase_low_umcsent(conn, cfg):
    _obs(conn, "consumer_sentiment", "2024-06-01", 60.0)
    _obs(conn, "vix_context", "2024-06-01", 25.0)
    st = estimate_l3(conn, "2024-06-01", cfg)
    assert st["phase"] == "fear"
    assert st["context"]["vix_context"]["used_for_phase"] is False


def test_euphoria_phase(conn, cfg):
    for i, (d, v) in enumerate(
        [("2024-01-01", 95.0), ("2024-02-01", 96.0), ("2024-03-01", 98.0), ("2024-04-01", 102.0)]
    ):
        _obs(conn, "consumer_sentiment", d, v)
    st = estimate_l3(conn, "2024-04-01", cfg)
    assert st["phase"] == "euphoria"
    assert st["confidence"] == 0.65


def test_neutral_default(conn, cfg):
    _obs(conn, "consumer_sentiment", "2024-06-01", 82.0)
    st = estimate_l3(conn, "2024-06-01", cfg)
    assert st["phase"] == "neutral"


def test_vix_does_not_drive_phase(conn, cfg):
    _obs(conn, "consumer_sentiment", "2024-06-01", 82.0)
    _obs(conn, "vix_context", "2024-06-01", 12.0)
    st_low = estimate_l3(conn, "2024-06-01", cfg)
    conn.execute("DELETE FROM observations WHERE series_id='vix_context'")
    _obs(conn, "vix_context", "2024-06-01", 80.0)
    st_high = estimate_l3(conn, "2024-06-01", cfg)
    assert st_low["phase"] == st_high["phase"] == "neutral"
    assert st_high["inputs"]["vix_context"] == 80.0


def test_missing_umcsent(conn, cfg):
    st = estimate_l3(conn, "2024-06-01", cfg)
    assert st["phase"] == "neutral"
    assert st["confidence"] == 0.20
