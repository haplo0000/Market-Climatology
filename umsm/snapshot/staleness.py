"""Staleness classification for reporting — no layer logic changes."""

from __future__ import annotations

from typing import Any

# Policy bands (docs/STALENESS_POLICY.md)
BAND_OK_HOURS = 168.0  # 7 days
BAND_STALE_HOURS = 720.0  # 30 days


def staleness_band(hours: float | None) -> str:
    if hours is None or hours >= 9999:
        return "missing"
    if hours <= BAND_OK_HOURS:
        return "fresh"
    if hours <= BAND_STALE_HOURS:
        return "stale"
    return "very_stale"


def staleness_label(band: str) -> str:
    return {
        "fresh": "fresh (<=7d)",
        "stale": "stale (8-30d)",
        "very_stale": "very stale (>30d; monthly macro typical)",
        "missing": "missing",
    }.get(band, band)


def format_staleness_line(layer_code: str, info: dict[str, Any]) -> str:
    hours = info.get("hours")
    legacy_flag = info.get("flag", "n/a")
    band = staleness_band(hours if isinstance(hours, (int, float)) else None)
    if isinstance(hours, (int, float)) and hours < 9999:
        hours_str = f"{hours:.0f}h ({hours / 24:.1f}d)"
    else:
        hours_str = "n/a"
    return (
        f"    {layer_code}  {staleness_label(band):32}  {hours_str}"
        f"  [composer: {legacy_flag}]"
    )


def monthly_layer_codes() -> frozenset[str]:
    """Layers primarily driven by monthly releases (forward-filled on daily calendar)."""
    return frozenset({"L2", "L3", "L4"})


def staleness_caveat(layer_code: str, band: str) -> str | None:
    if layer_code in monthly_layer_codes() and band == "very_stale":
        return "monthly series; phase may be unchanged since last release"
    if band == "missing":
        return "no observation backing for this layer"
    return None
