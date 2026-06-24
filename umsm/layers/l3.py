"""L3 placeholder — no external data in Phase 2A."""

from __future__ import annotations

from typing import Any


def estimate_l3(_conn, as_of: str, cfg: dict[str, Any]) -> dict[str, Any]:
    return {
        "layer": "L3",
        "status": cfg["l3"]["status"],
        "field": cfg["l3"]["field"],
        "phase": "placeholder",
        "confidence": 0.0,
        "staleness_hours": None,
        "inputs": {},
        "as_of": as_of,
    }
