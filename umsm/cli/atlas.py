"""CLI handlers for Market State Atlas (Phase 4 A0/A1)."""

from __future__ import annotations

from umsm.atlas.core import run_atlas_nearest
from umsm.atlas.explain import run_atlas_explain


def run_atlas_nearest_command(snapshot_date: str | None = None) -> int:
    try:
        print(run_atlas_nearest(snapshot_date))
    except RuntimeError as exc:
        print(str(exc))
        return 1
    return 0


def run_atlas_explain_command(snapshot_date: str | None = None) -> int:
    try:
        print(run_atlas_explain(snapshot_date))
    except RuntimeError as exc:
        print(str(exc))
        return 1
    return 0