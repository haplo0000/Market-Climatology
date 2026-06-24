"""CLI handlers for SystemSnapshot commands."""

from __future__ import annotations

from umsm.snapshot.composer import (
    format_snapshot_summary,
    run_fetch_snapshot,
    run_snapshot_build,
)


def run_snapshot_build_command() -> int:
    result = run_snapshot_build()
    print("UMSM SystemSnapshots Built")
    print("==========================")
    print(f"  Snapshots: {result.snapshots_written}")
    if result.dates_skipped:
        print(f"  Skipped:   {result.dates_skipped} (incomplete layer set)")
    return 0


def run_snapshot_latest_command() -> int:
    snapshot = run_fetch_snapshot()
    if not snapshot:
        print("No snapshots found. Run: python -m umsm snapshot build")
        return 1
    print(format_snapshot_summary(snapshot))
    return 0


def run_snapshot_date_command(snapshot_date: str) -> int:
    snapshot = run_fetch_snapshot(snapshot_date)
    if not snapshot:
        print(f"No snapshot for date {snapshot_date}.")
        return 1
    print(format_snapshot_summary(snapshot))
    return 0
