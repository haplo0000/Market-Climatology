"""L4 Stage 1 catalog isolation tests."""

from __future__ import annotations

import sqlite3

import yaml

from umsm.config import load_layers_config
from umsm.layers.l2 import estimate_l2
from umsm.paths import PROJECT_ROOT


def test_catalog_no_price_on_l4():
    with open(PROJECT_ROOT / "config" / "series_catalog.yaml", encoding="utf-8") as f:
        catalog = yaml.safe_load(f)
    l4_series = {
        k: v for k, v in catalog["series"].items() if v.get("primary_layer") == "L4"
    }
    assert "capacity_util" in l4_series
    for sid, spec in l4_series.items():
        assert spec.get("is_price_series") is not True, sid


def test_indprod_primary_layer_l2():
    with open(PROJECT_ROOT / "config" / "series_catalog.yaml", encoding="utf-8") as f:
        catalog = yaml.safe_load(f)
    assert catalog["series"]["indprod"]["primary_layer"] == "L2"


def test_l4_active_rule_l4a_in_config():
    layers = load_layers_config()
    assert layers["l4"]["status"] == "active"
    assert layers["l4"]["rule_l4a"] == "business_activity_only"
    assert layers["l4"]["field"] == "corporate_health_phase"


def test_l2_unchanged_with_l4_data_present():
    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row
    conn.execute(
        """
        CREATE TABLE observations (
            series_id TEXT NOT NULL,
            observation_date TEXT NOT NULL,
            release_date TEXT NOT NULL,
            value REAL NOT NULL
        )
        """
    )
    for d, v in [("2024-04-01", 4.0), ("2024-05-01", 3.9), ("2024-06-01", 3.8)]:
        conn.execute(
            "INSERT INTO observations VALUES ('unemployment',?,?,?)",
            (d, d, v),
        )
    for d, v in [("2024-04-01", 100.0), ("2024-05-01", 100.5), ("2024-06-01", 101.0)]:
        conn.execute(
            "INSERT INTO observations VALUES ('indprod',?,?,?)",
            (d, d, v),
        )
    for d, v in [("2023-06-01", 300.0), ("2024-06-01", 310.0)]:
        conn.execute(
            "INSERT INTO observations VALUES ('cpi',?,?,?)",
            (d, d, v),
        )
    conn.execute(
        "INSERT INTO observations VALUES ('capacity_util','2024-06-01','2024-06-01',77.0)"
    )
    conn.commit()
    cfg = {"l2": load_layers_config()["l2"]}
    st = estimate_l2(conn, "2024-06-01", cfg)
    assert st["phase"] == "expansion"
    assert st["field"] == "growth_phase"
