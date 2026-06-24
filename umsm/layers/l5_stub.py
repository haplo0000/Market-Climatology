"""L5 stub per LAYER_DEFINITIONS v1.1 — awaiting upstream layers."""

from __future__ import annotations

from typing import Any


def estimate_l5(_conn, as_of: str, cfg: dict[str, Any]) -> dict[str, Any]:
    placeholder = cfg["l5"]["placeholder_state"]
    return {
        "layer": "L5",
        "status": cfg["l5"]["status"],
        "field": cfg["l5"]["field"],
        "phase": cfg["l5"]["values"][0],
        "confidence": 0.0,
        "staleness_hours": None,
        "inputs": dict(placeholder),
        "as_of": as_of,
    }
