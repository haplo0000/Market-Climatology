"""UMSM command-line interface."""

from __future__ import annotations

import argparse
import sys


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="umsm",
        description="Unified Market System Model — snapshot platform (Phase 2A)",
    )
    sub = parser.add_subparsers(dest="command")

    sub.add_parser("status", help="Show platform health and initialization state")

    db = sub.add_parser("db", help="Database management")
    db_sub = db.add_subparsers(dest="db_command", required=True)
    db_sub.add_parser("init", help="Apply migrations and seed series catalog")

    # Reserved for Steps C–F (not implemented in Step A)
    ingest = sub.add_parser("ingest", help="Ingest observations (Step C)")
    ingest.add_argument("--skip-fred", action="store_true")
    ingest.add_argument("--skip-yahoo", action="store_true")

    layers = sub.add_parser("layers", help="Layer state management")
    layers_sub = layers.add_subparsers(dest="layers_command", required=True)
    layers_sub.add_parser("build", help="Compute layer states (L1/L2/L3/L6 active; L4/L5 stub)")

    snap = sub.add_parser("snapshot", help="SystemSnapshot management (Step E)")
    snap_sub = snap.add_subparsers(dest="snapshot_command", required=True)
    snap_sub.add_parser("build", help="Compose snapshots from layer_states")
    snap_sub.add_parser("latest", help="Show most recent snapshot")
    snap_date = snap_sub.add_parser("date", help="Show snapshot for a date")
    snap_date.add_argument("snapshot_date", help="YYYY-MM-DD")

    report = sub.add_parser("report", help="Snapshot reports and health checks (Step F)")
    report_sub = report.add_subparsers(dest="report_command", required=True)
    report_sub.add_parser("latest", help="Detailed report for latest snapshot")
    report_date = report_sub.add_parser("date", help="Detailed report for a date")
    report_date.add_argument("snapshot_date", help="YYYY-MM-DD")
    report_range = report_sub.add_parser("range", help="Summary report for date range")
    report_range.add_argument("start_date", help="YYYY-MM-DD start")
    report_range.add_argument("end_date", help="YYYY-MM-DD end")
    report_sub.add_parser("health", help="Platform health and integrity checks")

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command is None:
        # Default per v1.1: snapshot inspection — not available until Step F
        from umsm.cli.status import format_status

        print(format_status())
        print()
        print("Hint: use `umsm status`, `umsm snapshot latest`, or `umsm report latest`.")
        return 0

    if args.command == "status":
        from umsm.cli.status import run_status

        return run_status()

    if args.command == "db":
        if args.db_command == "init":
            from umsm.cli.db import run_db_init

            return run_db_init()
        print(f"Unknown db subcommand: {args.db_command}")
        return 1

    if args.command == "ingest":
        from umsm.cli.ingest import run_ingest_command

        return run_ingest_command(skip_fred=args.skip_fred, skip_yahoo=args.skip_yahoo)

    if args.command == "layers":
        if args.layers_command == "build":
            from umsm.cli.layers import run_layers_build

            return run_layers_build()
        print(f"Unknown layers subcommand: {args.layers_command}")
        return 1

    if args.command == "snapshot":
        if args.snapshot_command == "build":
            from umsm.cli.snapshot import run_snapshot_build_command

            return run_snapshot_build_command()
        if args.snapshot_command == "latest":
            from umsm.cli.snapshot import run_snapshot_latest_command

            return run_snapshot_latest_command()
        if args.snapshot_command == "date":
            from umsm.cli.snapshot import run_snapshot_date_command

            return run_snapshot_date_command(args.snapshot_date)
        print(f"Unknown snapshot subcommand: {args.snapshot_command}")
        return 1

    if args.command == "report":
        if args.report_command == "latest":
            from umsm.cli.report import run_report_latest_command

            return run_report_latest_command()
        if args.report_command == "date":
            from umsm.cli.report import run_report_date_command

            return run_report_date_command(args.snapshot_date)
        if args.report_command == "range":
            from umsm.cli.report import run_report_range_command

            return run_report_range_command(args.start_date, args.end_date)
        if args.report_command == "health":
            from umsm.cli.report import run_report_health_command

            return run_report_health_command()
        print(f"Unknown report subcommand: {args.report_command}")
        return 1

    parser.print_help()
    return 1


if __name__ == "__main__":
    sys.exit(main())
