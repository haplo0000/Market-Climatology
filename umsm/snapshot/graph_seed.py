"""Static seed interaction graph — hypothesis edges only, no learning (Phase 2A)."""

from __future__ import annotations

from typing import Any

from umsm.config import load_umsm_config

# Aligned with mve/config.yaml transitions (exploratory edges + primary L1→L2).
SEED_EDGES: list[dict[str, Any]] = [
    {
        "edge_id": "L1→L2",
        "source_layer": "L1",
        "target_layer": "L2",
        "interaction_type": "hypothesized",
        "weight": 0.0,
        "weight_confidence": 0.1,
        "lag_min_days": 90,
        "lag_max_days": 270,
        "primary": True,
        "evidence_count": 0,
    },
    {
        "edge_id": "L1→L6",
        "source_layer": "L1",
        "target_layer": "L6",
        "interaction_type": "hypothesized",
        "weight": 0.0,
        "weight_confidence": 0.1,
        "lag_min_days": 30,
        "lag_max_days": 120,
        "primary": False,
        "evidence_count": 0,
    },
    {
        "edge_id": "L2→L6",
        "source_layer": "L2",
        "target_layer": "L6",
        "interaction_type": "hypothesized",
        "weight": 0.0,
        "weight_confidence": 0.1,
        "lag_min_days": 30,
        "lag_max_days": 180,
        "primary": False,
        "evidence_count": 0,
    },
]


def seed_interaction_graph() -> dict[str, Any]:
    snap_cfg = load_umsm_config()["snapshot"]
    return {
        "hypothesis_id": snap_cfg["hypothesis_id"],
        "version": "seed-v1",
        "learning_enabled": False,
        "edges": SEED_EDGES,
    }
