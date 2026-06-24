"""L5 Stage 1 estimator tests."""

from __future__ import annotations

import pytest

from umsm.config import load_layers_config
from umsm.layers.l5 import estimate_l5


def _layer(phase: str, confidence: float = 0.8, field: str = "x") -> dict:
    return {"phase": phase, "confidence": confidence, "staleness_hours": 24.0, "field": field}


@pytest.fixture
def cfg():
    return {"l5": load_layers_config()["l5"]}


def test_aligned_all_bullish(cfg):
    upstream = {
        "L1": _layer("expansion"),
        "L2": _layer("expansion"),
        "L3": _layer("optimism"),
        "L4": _layer("strong"),
        "L6": _layer("uptrend"),
    }
    st = estimate_l5(None, "2024-06-01", cfg, upstream_states=upstream)
    assert st["phase"] in ("aligned", "redundant")
    assert st["cross_layer_coherence"] >= 0.70
    assert st["dissent_pairs"] == []


def test_fragmented_l3_l6(cfg):
    upstream = {
        "L1": _layer("expansion"),
        "L2": _layer("expansion"),
        "L3": _layer("fear"),
        "L4": _layer("strong"),
        "L6": _layer("uptrend"),
    }
    st = estimate_l5(None, "2024-06-01", cfg, upstream_states=upstream)
    pairs = {p["pair"] for p in st["dissent_pairs"]}
    assert "L3-L6" in pairs
    assert st["phase"] in ("fragmented", "mixed")
    assert st["system_tension_score"] > 0


def test_redundant_l2_l4(cfg):
    upstream = {
        "L1": _layer("expansion"),
        "L2": _layer("expansion"),
        "L3": _layer("optimism"),
        "L4": _layer("strong"),
        "L6": _layer("uptrend"),
    }
    st = estimate_l5(None, "2024-06-01", cfg, upstream_states=upstream)
    flagged = {f["pair"] for f in st["redundancy_flags"]}
    assert "L2-L4" in flagged


def test_transitioning_co_flip(cfg):
    prior = {
        "L1": _layer("expansion"),
        "L2": _layer("expansion"),
        "L3": _layer("neutral"),
        "L4": _layer("stable"),
        "L6": _layer("range"),
    }
    current = {
        "L1": _layer("late_cycle"),
        "L2": _layer("slowdown"),
        "L3": _layer("neutral"),
        "L4": _layer("stable"),
        "L6": _layer("range"),
    }
    st = estimate_l5(
        None,
        "2024-06-02",
        cfg,
        upstream_states=current,
        prior_upstream_states=prior,
        prior_as_of="2024-06-01",
    )
    assert st["phase"] == "transitioning"
    assert st["transition_summary"]["flip_count"] >= 2


def test_regime_inconsistent(cfg):
    upstream = {
        "L1": _layer("expansion"),
        "L2": _layer("expansion"),
        "L3": _layer("fear"),
        "L4": _layer("deteriorating"),
        "L6": _layer("downtrend"),
    }
    st = estimate_l5(None, "2024-06-01", cfg, upstream_states=upstream)
    assert st["regime_consistency"] == "inconsistent"


def test_rule_l5a_in_state(cfg):
    upstream = {"L1": _layer("expansion"), "L2": _layer("expansion")}
    st = estimate_l5(None, "2024-06-01", cfg, upstream_states=upstream)
    assert st["rule_l5a"] == "layer_states_only"
    assert "spx" not in str(st["inputs"]).lower()
    assert "close" not in str(st["inputs"]).lower()
