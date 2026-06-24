"""CLI handler for observation ingest."""

from __future__ import annotations

from umsm.ingest.engine import format_ingest_summary, run_ingest


def run_ingest_command(*, skip_fred: bool = False, skip_yahoo: bool = False) -> int:
    result = run_ingest(skip_fred=skip_fred, skip_yahoo=skip_yahoo)
    print(format_ingest_summary(result))
    return 0
