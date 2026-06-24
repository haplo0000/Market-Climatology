"""CLI handlers for snapshot reports and health checks."""

from __future__ import annotations

from umsm.snapshot.report import (
    run_report_date,
    run_report_episode,
    run_report_episodes_list,
    run_report_explain,
    run_report_health,
    run_report_latest,
    run_report_range,
    run_report_staleness,
)


def run_report_latest_command() -> int:
    try:
        print(run_report_latest())
    except RuntimeError as exc:
        print(str(exc))
        return 1
    return 0


def run_report_date_command(snapshot_date: str) -> int:
    try:
        print(run_report_date(snapshot_date))
    except RuntimeError as exc:
        print(str(exc))
        return 1
    return 0


def run_report_range_command(start: str, end: str) -> int:
    try:
        print(run_report_range(start, end))
    except (RuntimeError, ValueError) as exc:
        print(str(exc))
        return 1
    return 0


def run_report_health_command() -> int:
    print(run_report_health())
    return 0


def run_report_explain_command(snapshot_date: str | None = None) -> int:
    try:
        print(run_report_explain(snapshot_date))
    except RuntimeError as exc:
        print(str(exc))
        return 1
    return 0


def run_report_staleness_command(snapshot_date: str | None = None) -> int:
    try:
        print(run_report_staleness(snapshot_date))
    except RuntimeError as exc:
        print(str(exc))
        return 1
    return 0


def run_report_episode_command(episode_key: str) -> int:
    try:
        print(run_report_episode(episode_key))
    except (RuntimeError, ValueError) as exc:
        print(str(exc))
        return 1
    return 0


def run_report_episodes_list_command() -> int:
    print(run_report_episodes_list())
    return 0
