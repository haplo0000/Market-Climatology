"""L5 Stage 1 isolation and Rule L5-A tests."""

from __future__ import annotations

import inspect

import yaml

from umsm.config import load_layers_config
from umsm.layers import l5 as l5_module
from umsm.paths import PROJECT_ROOT
from umsm.snapshot.composer import compose_snapshot_for_date
from umsm.layers.l5 import estimate_l5


def test_l5_config_active():
    cfg = load_layers_config()
    assert cfg["l5"]["status"] == "active"
    assert cfg["l5"]["rule_l5a"] == "layer_states_only"
    assert "fragmented" in cfg["l5"]["values"]


def test_no_observations_in_l5_source():
    src = inspect.getsource(l5_module)
    assert "FROM observations" not in src
    assert "spx_close" not in src
    assert "conn.execute" not in src


def test_l5_inputs_layer_states_only():
    cfg = {"l5": load_layers_config()["l5"]}
    upstream = {
        "L3": {"phase": "fear", "confidence": 0.65, "field": "psychology_phase"},
        "L6": {"phase": "uptrend", "confidence": 0.85, "field": "market_structure"},
    }
    st = estimate_l5(None, "2024-06-01", cfg, upstream_states=upstream)
    assert set(st["inputs"].keys()).issubset({"L1", "L2", "L3", "L4", "L6"})
    for val in st["inputs"].values():
        assert set(val.keys()) <= {"phase", "confidence", "field"}


def test_build_order_l6_before_l5_reflected():
    cfg = {"l5": load_layers_config()["l5"]}
    upstream = {
        "L3": {"phase": "fear", "confidence": 0.65, "field": "psychology_phase"},
        "L6": {"phase": "uptrend", "confidence": 0.85, "field": "market_structure"},
    }
    st = estimate_l5(None, "2024-06-01", cfg, upstream_states=upstream)
    assert any(p["pair"] == "L3-L6" for p in st["dissent_pairs"])


def test_snapshot_dissent_map_populated():
    state = estimate_l5(
        None,
        "2024-06-01",
        {"l5": load_layers_config()["l5"]},
        upstream_states={
            "L3": {"phase": "fear", "confidence": 0.65, "field": "psychology_phase"},
            "L6": {"phase": "uptrend", "confidence": 0.85, "field": "market_structure"},
        },
    )
    dissent = list(state.get("dissent_pairs") or [])
    assert len(dissent) >= 1

    import json
    import sqlite3

    conn = sqlite3.connect(":memory:")
    conn.row_factory = sqlite3.Row

    def row(layer_id, code, state_data, conf=0.5, stale=24.0):
        return {
            "layer_id": layer_id,
            "layer_code": code,
            "state_data": json.dumps(state_data),
            "state_confidence": conf,
            "staleness_hours": stale,
            "estimator_version": "test",
        }

    layers = [
        row(1, "L1", {"field": "credit_cycle_phase", "phase": "expansion"}),
        row(2, "L2", {"field": "growth_phase", "phase": "expansion"}),
        row(3, "L3", {"field": "psychology_phase", "phase": "fear"}),
        row(4, "L4", {"field": "corporate_health_phase", "phase": "stable"}),
        row(5, "L5", state),
        row(6, "L6", {"field": "market_structure", "phase": "uptrend"}),
    ]
    snap = compose_snapshot_for_date(
        "2024-06-01",
        layers,
        snap_cfg={"hypothesis_id": "H-linear-v1", "version": "v1", "l5_status_field": "active"},
    )
    assert len(snap["dissent_map"]) >= 1
    l5_layer = next(l for l in snap["layer_states"] if l["layer_code"] == "L5")
    assert l5_layer["active"] is True
    assert l5_layer["phase"] != "awaiting_upstream_layers"


def test_catalog_no_l5_observations_series():
    with open(PROJECT_ROOT / "config" / "series_catalog.yaml", encoding="utf-8") as f:
        catalog = yaml.safe_load(f)
    for spec in catalog["series"].values():
        assert spec.get("primary_layer") != "L5"
