"""L4 Stage 1 estimator tests."""

from __future__ import annotations

import sqlite3

import pytest

from umsm.config import load_layers_config
from umsm.layers.l4 import estimate_l4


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


def _indprod_months(conn, start_year: int, start_month: int, base: float, step: float) -> None:
    y, m = start_year, start_month
    for i in range(14):
        _obs(conn, "indprod", f"{y:04d}-{m:02d}-01", base + step * i)
        m += 1
        if m > 12:
            m = 1
            y += 1


@pytest.fixture
def cfg():
    return {"l4": load_layers_config()["l4"], "meta": {}}


def test_deteriorating_phase_low_yoy(conn, cfg):
    _indprod_months(conn, 2023, 5, 110.0, -1.0)
    _obs(conn, "capacity_util", "2024-06-01", 75.0)
    st = estimate_l4(conn, "2024-06-01", cfg)
    assert st["phase"] == "deteriorating"
    assert st["field"] == "corporate_health_phase"


def test_exceptional_phase(conn, cfg):
    _indprod_months(conn, 2023, 5, 100.0, 0.5)
    _obs(conn, "capacity_util", "2024-06-01", 81.0)
    st = estimate_l4(conn, "2024-06-01", cfg)
    assert st["phase"] == "exceptional"
    assert st["inputs"]["indprod_yoy_pct"] is not None
    assert st["inputs"]["indprod_yoy_pct"] >= 4.0


def test_stable_default(conn, cfg):
    _indprod_months(conn, 2023, 5, 100.0, 0.08)
    _obs(conn, "capacity_util", "2024-06-01", 77.0)
    st = estimate_l4(conn, "2024-06-01", cfg)
    assert st["phase"] == "stable"


def test_confidence_two_cores(conn, cfg):
    _indprod_months(conn, 2023, 5, 100.0, 0.08)
    _obs(conn, "capacity_util", "2024-06-01", 77.0)
    st = estimate_l4(conn, "2024-06-01", cfg)
    assert st["confidence"] == 0.70


def test_optimism_boosts_confidence_not_phase(conn, cfg):
    _indprod_months(conn, 2023, 5, 100.0, 0.08)
    _obs(conn, "capacity_util", "2024-06-01", 77.0)
    base = estimate_l4(conn, "2024-06-01", cfg)
    _obs(conn, "business_optimism", "2024-06-01", 110.0)
    boosted = estimate_l4(conn, "2024-06-01", cfg)
    assert base["phase"] == boosted["phase"] == "stable"
    assert boosted["confidence"] == 0.80
    assert boosted["inputs"]["business_optimism"] == 110.0


def test_missing_cores(conn, cfg):
    st = estimate_l4(conn, "2024-06-01", cfg)
    assert st["phase"] == "stable"
    assert st["confidence"] == 0.20
