"""UMSM command-line interface."""

from __future__ import annotations

import argparse
import sys


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="umsm",
        description="Unified Market System Model — market-state intelligence (Stabilization)",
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
    layers_sub.add_parser("build", help="Compute layer states (all layers active)")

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
    report_sub.add_parser("explain", help="Plain-language explainability for latest snapshot")
    report_explain = report_sub.add_parser("explain-date", help="Explainability for a date")
    report_explain.add_argument("snapshot_date", help="YYYY-MM-DD")
    report_sub.add_parser("staleness", help="Staleness dashboard for latest snapshot")
    report_stale = report_sub.add_parser("staleness-date", help="Staleness dashboard for a date")
    report_stale.add_argument("snapshot_date", help="YYYY-MM-DD")
    report_ep = report_sub.add_parser("episode", help="Episode report (E1–E8 or YYYY-MM-DD)")
    report_ep.add_argument("episode_key", help="Episode id or anchor date")
    report_sub.add_parser("episodes", help="List pre-registered stress episodes")

    atlas = sub.add_parser("atlas", help="Market State Atlas — retrospective analog search")
    atlas_sub = atlas.add_subparsers(dest="atlas_command", required=True)
    atlas_sub.add_parser("nearest", help="Top-10 analogs for latest snapshot")
    atlas_nearest = atlas_sub.add_parser("nearest-date", help="Top-10 analogs for a date")
    atlas_nearest.add_argument("snapshot_date", help="YYYY-MM-DD")
    atlas_sub.add_parser("explain-nearest", help="Explain top-10 analog matches for latest snapshot")
    atlas_explain = atlas_sub.add_parser("explain-date", help="Explain top-10 analog matches for a date")
    atlas_explain.add_argument("snapshot_date", help="YYYY-MM-DD")
    atlas_sub.add_parser("rarity", help="State frequency and rarity for latest snapshot")
    atlas_rarity = atlas_sub.add_parser("rarity-date", help="State frequency and rarity for a date")
    atlas_rarity.add_argument("snapshot_date", help="YYYY-MM-DD")
    atlas_sub.add_parser("timeline", help="State timeline for latest snapshot")
    atlas_timeline = atlas_sub.add_parser("timeline-date", help="State timeline for a date")
    atlas_timeline.add_argument("snapshot_date", help="YYYY-MM-DD")
    atlas_sub.add_parser("narrative", help="Human-readable market-state narrative for latest snapshot")
    atlas_narrative = atlas_sub.add_parser("narrative-date", help="Market-state narrative for a date")
    atlas_narrative.add_argument("snapshot_date", help="YYYY-MM-DD")

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command is None:
        # Default per v1.1: snapshot inspection — not available until Step F
        from umsm.cli.status import format_status

        print(format_status())
        print()
        print("Hint: use `umsm report latest`, `umsm report explain`, or `umsm report health`.")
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
        if args.report_command == "explain":
            from umsm.cli.report import run_report_explain_command

            return run_report_explain_command()
        if args.report_command == "explain-date":
            from umsm.cli.report import run_report_explain_command

            return run_report_explain_command(args.snapshot_date)
        if args.report_command == "staleness":
            from umsm.cli.report import run_report_staleness_command

            return run_report_staleness_command()
        if args.report_command == "staleness-date":
            from umsm.cli.report import run_report_staleness_command

            return run_report_staleness_command(args.snapshot_date)
        if args.report_command == "episode":
            from umsm.cli.report import run_report_episode_command

            return run_report_episode_command(args.episode_key)
        if args.report_command == "episodes":
            from umsm.cli.report import run_report_episodes_list_command

            return run_report_episodes_list_command()
        print(f"Unknown report subcommand: {args.report_command}")
        return 1

    if args.command == "atlas":
        if args.atlas_command == "nearest":
            from umsm.cli.atlas import run_atlas_nearest_command

            return run_atlas_nearest_command()
        if args.atlas_command == "nearest-date":
            from umsm.cli.atlas import run_atlas_nearest_command

            return run_atlas_nearest_command(args.snapshot_date)
        if args.atlas_command == "explain-nearest":
            from umsm.cli.atlas import run_atlas_explain_command

            return run_atlas_explain_command()
        if args.atlas_command == "explain-date":
            from umsm.cli.atlas import run_atlas_explain_command

            return run_atlas_explain_command(args.snapshot_date)
        if args.atlas_command == "rarity":
            from umsm.cli.atlas import run_atlas_rarity_command

            return run_atlas_rarity_command()
        if args.atlas_command == "rarity-date":
            from umsm.cli.atlas import run_atlas_rarity_command

            return run_atlas_rarity_command(args.snapshot_date)
        if args.atlas_command == "timeline":
            from umsm.cli.atlas import run_atlas_timeline_command

            return run_atlas_timeline_command()
        if args.atlas_command == "timeline-date":
            from umsm.cli.atlas import run_atlas_timeline_command

            return run_atlas_timeline_command(args.snapshot_date)
        if args.atlas_command == "narrative":
            from umsm.cli.atlas import run_atlas_narrative_command

            return run_atlas_narrative_command()
        if args.atlas_command == "narrative-date":
            from umsm.cli.atlas import run_atlas_narrative_command

            return run_atlas_narrative_command(args.snapshot_date)
        print(f"Unknown atlas subcommand: {args.atlas_command}")
        return 1

    parser.print_help()
    return 1


if __name__ == "__main__":
    sys.exit(main())
