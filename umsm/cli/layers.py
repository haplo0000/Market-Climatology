"""CLI handler for layer state build."""

from __future__ import annotations

from umsm.layers.engine import format_build_summary, run_build_layers


def run_layers_build() -> int:
    result = run_build_layers()
    print(format_build_summary(result))
    return 0
