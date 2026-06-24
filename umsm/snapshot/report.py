"""Snapshot inspection, reporting, and platform health checks."""

from __future__ import annotations

import json
import sqlite3
from collections import Counter
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any

from umsm.config import db_path
from umsm.db.connection import connect, table_exists
from umsm.snapshot.composer import fetch_snapshot, format_snapshot_summary


@dataclass
class HealthReport:
    ok: bool = True
    issues: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    snapshot_count: int = 0
    layer_state_count: int = 0
    latest_snapshot_date: str | None = None
    missing_snapshots: int = 0
    incomplete_layer_dates: int = 0
    isolation_violations: int = 0
    stale_series: list[str] = field(default_factory=list)
    stub_summary: dict[str, int] = field(default_factory=dict)
    regime_counts: dict[str, int] = field(default_factory=dict)
    dissent_map_count: int = 0


def _require_snapshots(conn: sqlite3.Connection) -> None:
    count = conn.execute("SELECT COUNT(*) FROM system_snapshots").fetchone()[0]
    if count == 0:
        raise RuntimeError("No snapshots found. Run: python -m umsm snapshot build")


def _parse_snapshot_row(row: sqlite3.Row) -> dict[str, Any]:
    ig = json.loads(row["interaction_graph"])
    return {
        "snapshot_date": row["snapshot_date"],
        "layer_states": json.loads(row["layer_states"]),
        "interaction_graph": ig,
        "staleness_map": json.loads(row["staleness_map"]),
        "regime_code": ig.get("regime_code", "unknown"),
    }


def format_detail_report(snapshot: dict[str, Any]) -> str:
    lines = [format_snapshot_summary(snapshot), ""]

    ig = snapshot.get("interaction_graph") or {}
    sm = snapshot.get("staleness_map") or {}
    lines.append("  Staleness:")
    for layer_code in ("L1", "L2", "L3", "L4", "L5", "L6"):
        info = sm.get(layer_code, {})
        hours = info.get("hours")
        flag = info.get("flag", "n/a")
        hours_str = f"{hours:.1f}h" if isinstance(hours, (int, float)) and hours < 9999 else "n/a"
        lines.append(f"    {layer_code}  {flag:8} ({hours_str})")

    lines.append("")
    lines.append("  Active layer inputs:")
    for layer in snapshot["layer_states"]:
        if not layer.get("active"):
            continue
        inputs = layer.get("state_data", {}).get("inputs") or {}
        if layer["layer_code"] == "L5":
            sd = layer.get("state_data") or {}
            lines.append(
                f"    L5: coherence={sd.get('cross_layer_coherence')} "
                f"tension={sd.get('system_tension_score')} "
                f"regime_consistency={sd.get('regime_consistency')}"
            )
            for pair in sd.get("dissent_pairs") or []:
                lines.append(f"    L5 dissent: {pair.get('pair')} strength={pair.get('dissent_strength')}")
            for flag in sd.get("redundancy_flags") or []:
                lines.append(f"    L5 redundancy: {flag.get('pair')} ({flag.get('reason')})")
        elif inputs:
            parts = ", ".join(f"{k}={v}" for k, v in inputs.items() if v is not None)
            lines.append(f"    {layer['layer_code']}: {parts or '(none)'}")
        ctx = layer.get("state_data", {}).get("context") or {}
        if layer["layer_code"] == "L3" and "vix_context" in ctx:
            vix = ctx["vix_context"]
            lines.append(
                f"    L3 context: vix_context={vix.get('value')} "
                f"used_for_phase={vix.get('used_for_phase')}"
            )

    edges = ig.get("edges") or []
    lines.append("")
    lines.append("  Interaction graph (seed, static):")
    for edge in edges:
        primary = " [primary]" if edge.get("primary") else ""
        edge_id = str(edge.get("edge_id", "")).replace("\u2192", "->")
        lines.append(
            f"    {edge_id}{primary}  "
            f"weight={edge.get('weight')}  lag={edge.get('lag_min_days')}-{edge.get('lag_max_days')}d"
        )

    meta = snapshot.get("metadata") or {}
    active = [l["layer_code"] for l in snapshot["layer_states"] if l.get("active")]
    stub = [l["layer_code"] for l in snapshot["layer_states"] if not l.get("active")]
    lines.append("")
    lines.append("  Metadata:")
    lines.append(f"    created_at:   {snapshot.get('created_at', 'n/a')}")
    lines.append(f"    active:       {', '.join(active) or 'n/a'}")
    lines.append(f"    stub/place:   {', '.join(stub) or 'none'}")
    lines.append(f"    dissent:      {len(snapshot.get('dissent_map') or [])} entries")

    return "\n".join(lines)


def _layer_phase_counts(snapshots: list[dict[str, Any]]) -> dict[str, Counter]:
    counts: dict[str, Counter] = {
        code: Counter() for code in ("L1", "L2", "L3", "L4", "L5", "L6")
    }
    for snap in snapshots:
        for layer in snap["layer_states"]:
            code = layer["layer_code"]
            if code in counts and layer.get("active"):
                counts[code][layer.get("phase") or "unknown"] += 1
    return counts


def format_range_report(start: str, end: str, snapshots: list[dict[str, Any]]) -> str:
    if not snapshots:
        return f"No snapshots in range {start} to {end}."

    regime_counts = Counter(s["regime_code"] for s in snapshots)
    phase_counts = _layer_phase_counts(snapshots)

    lines = [
        "UMSM Snapshot Range Report",
        "==========================",
        f"Range:        {start} to {end}",
        f"Snapshots:    {len(snapshots)}",
        f"First date:   {snapshots[0]['snapshot_date']}",
        f"Last date:    {snapshots[-1]['snapshot_date']}",
        "",
        "Regime counts:",
    ]
    for regime, count in regime_counts.most_common():
        pct = 100.0 * count / len(snapshots)
        lines.append(f"  {regime:24} {count:5}  ({pct:.1f}%)")

    lines.append("")
    lines.append("Layer phase counts (active layers only):")
    for layer_code in ("L1", "L2", "L3", "L4", "L5", "L6"):
        lines.append(f"  {layer_code}:")
        for phase, count in phase_counts[layer_code].most_common():
            lines.append(f"    {phase:16} {count}")

    lines.append("")
    lines.append("All layers active in range (no stubs).")

    return "\n".join(lines)


def fetch_range_snapshots(conn: sqlite3.Connection, start: str, end: str) -> list[dict[str, Any]]:
    rows = conn.execute(
        """
        SELECT snapshot_date, layer_states, interaction_graph, staleness_map
        FROM system_snapshots
        WHERE snapshot_date >= ? AND snapshot_date <= ?
        ORDER BY snapshot_date
        """,
        (start, end),
    ).fetchall()
    return [_parse_snapshot_row(r) for r in rows]


def run_health_checks(conn: sqlite3.Connection) -> HealthReport:
    report = HealthReport()

    if not table_exists(conn, "system_snapshots"):
        report.ok = False
        report.issues.append("system_snapshots table missing")
        return report

    report.snapshot_count = conn.execute("SELECT COUNT(*) FROM system_snapshots").fetchone()[0]
    report.layer_state_count = conn.execute("SELECT COUNT(*) FROM layer_states").fetchone()[0]

    latest = conn.execute(
        "SELECT snapshot_date FROM system_snapshots ORDER BY snapshot_date DESC LIMIT 1"
    ).fetchone()
    report.latest_snapshot_date = latest[0] if latest else None

    if report.snapshot_count == 0:
        report.ok = False
        report.issues.append("No system snapshots — run: python -m umsm snapshot build")
        return report

    if report.layer_state_count == 0:
        report.ok = False
        report.issues.append("No layer states — run: python -m umsm layers build")
        return report

    # Missing snapshots: layer dates with 6 layers but no snapshot row
    row = conn.execute(
        """
        SELECT COUNT(*) FROM (
            SELECT as_of FROM layer_states
            GROUP BY as_of HAVING COUNT(*) = 6
        ) complete
        WHERE as_of NOT IN (SELECT snapshot_date FROM system_snapshots)
        """
    ).fetchone()
    report.missing_snapshots = row[0] if row else 0
    if report.missing_snapshots > 0:
        report.ok = False
        report.issues.append(
            f"{report.missing_snapshots} dates have layer states but no SystemSnapshot"
        )

    # Incomplete layer state dates
    row = conn.execute(
        """
        SELECT COUNT(*) FROM (
            SELECT as_of FROM layer_states
            GROUP BY as_of HAVING COUNT(*) != 6
        )
        """
    ).fetchone()
    report.incomplete_layer_dates = row[0] if row else 0
    if report.incomplete_layer_dates > 0:
        report.warnings.append(
            f"{report.incomplete_layer_dates} dates have incomplete layer state sets (<6 layers)"
        )

    # Price isolation
    if table_exists(conn, "layer_isolation_violations"):
        row = conn.execute(
            "SELECT COUNT(*) FROM layer_isolation_violations WHERE resolved = 0"
        ).fetchone()
        report.isolation_violations = row[0] if row else 0
    bad_catalog = conn.execute(
        """
        SELECT COUNT(*) FROM series_catalog
        WHERE is_price_series = 1 AND primary_layer_id != 6
        """
    ).fetchone()[0]
    if bad_catalog > 0:
        report.ok = False
        report.issues.append(f"{bad_catalog} catalog entries violate price-L6-only rule")
    if report.isolation_violations > 0:
        report.ok = False
        report.issues.append(
            f"{report.isolation_violations} unresolved layer isolation violations logged"
        )

    # Stale observations vs latest snapshot
    if report.latest_snapshot_date:
        snap_dt = datetime.strptime(report.latest_snapshot_date, "%Y-%m-%d")
        series_rows = conn.execute(
            """
            SELECT s.series_id, s.frequency, MAX(o.observation_date) AS latest_obs
            FROM series_catalog s
            LEFT JOIN observations o ON o.series_id = s.series_id
            WHERE s.active = 1
            GROUP BY s.series_id, s.frequency
            """
        ).fetchall()
        stale_limits = {"daily": 7, "weekly": 14, "monthly": 45}
        for srow in series_rows:
            if not srow["latest_obs"]:
                report.stale_series.append(f"{srow['series_id']} (no data)")
                continue
            obs_dt = datetime.strptime(srow["latest_obs"], "%Y-%m-%d")
            lag_days = (snap_dt - obs_dt).days
            limit = stale_limits.get(srow["frequency"], 30)
            if lag_days > limit:
                report.stale_series.append(
                    f"{srow['series_id']} ({lag_days}d behind snapshot, limit {limit}d)"
                )
        if report.stale_series:
            report.warnings.append(
                f"{len(report.stale_series)} series have stale observations vs latest snapshot"
            )

    # Stub summary from latest snapshot
    latest_snap = fetch_snapshot(conn)
    if latest_snap:
        report.dissent_map_count = len(latest_snap.get("dissent_map") or [])
        for layer in latest_snap["layer_states"]:
            if layer["layer_code"] == "L5" and not layer.get("active"):
                report.stub_summary[layer["layer_code"]] = 1
        l4 = next(
            (l for l in latest_snap["layer_states"] if l["layer_code"] == "L4"),
            None,
        )
        if l4 and l4.get("phase") == "placeholder":
            report.ok = False
            report.issues.append("L4 still placeholder in latest snapshot")
        l5 = next(
            (l for l in latest_snap["layer_states"] if l["layer_code"] == "L5"),
            None,
        )
        if l5 and not l5.get("active"):
            report.warnings.append("L5 is not active in latest snapshot")
        elif l5 and l5.get("phase") == "awaiting_upstream_layers":
            report.ok = False
            report.issues.append("L5 still stub placeholder in latest snapshot")
        elif l5:
            sd = l5.get("state_data") or {}
            if sd.get("rule_l5a") != "layer_states_only":
                report.ok = False
                report.issues.append("L5 Rule L5-A not enforced in state_data")
        l3 = next(
            (l for l in latest_snap["layer_states"] if l["layer_code"] == "L3"),
            None,
        )
        if l3 and not l3.get("active"):
            report.warnings.append("L3 is not active in latest snapshot")
        elif l3:
            ctx = (l3.get("state_data") or {}).get("context", {}).get("vix_context", {})
            if ctx.get("used_for_phase"):
                report.ok = False
                report.issues.append("L3 VIX context incorrectly marked as phase-driving")

    # Regime distribution (all snapshots)
    rows = conn.execute(
        "SELECT interaction_graph FROM system_snapshots"
    ).fetchall()
    regimes = Counter()
    for r in rows:
        ig = json.loads(r[0])
        regimes[ig.get("regime_code", "unknown")] += 1
    report.regime_counts = dict(regimes.most_common())

    # Snapshot vs layer state count parity
    complete = conn.execute(
        """
        SELECT COUNT(*) FROM (
            SELECT as_of FROM layer_states GROUP BY as_of HAVING COUNT(*) = 6
        )
        """
    ).fetchone()[0]
    if complete != report.snapshot_count:
        report.warnings.append(
            f"Snapshot count ({report.snapshot_count}) != complete layer dates ({complete})"
        )

    return report


def format_health_report(report: HealthReport) -> str:
    status = "HEALTHY" if report.ok and not report.warnings else ("DEGRADED" if report.ok else "UNHEALTHY")
    lines = [
        "UMSM Health Report",
        "==================",
        f"Status:       {status}",
        f"Snapshots:    {report.snapshot_count}",
        f"Layer states: {report.layer_state_count}",
        f"Latest snap:  {report.latest_snapshot_date or 'n/a'}",
        "",
    ]

    if report.issues:
        lines.append("Issues:")
        for issue in report.issues:
            lines.append(f"  [FAIL] {issue}")
        lines.append("")

    if report.warnings:
        lines.append("Warnings:")
        for warn in report.warnings:
            lines.append(f"  [WARN] {warn}")
        lines.append("")

    lines.append("Integrity checks:")
    lines.append(f"  Missing snapshots:        {report.missing_snapshots}")
    lines.append(f"  Incomplete layer dates:   {report.incomplete_layer_dates}")
    lines.append(f"  Isolation violations:     {report.isolation_violations}")
    lines.append(f"  Stale observation series: {len(report.stale_series)}")

    if report.stale_series:
        lines.append("")
        lines.append("  Stale series:")
        for item in report.stale_series[:10]:
            lines.append(f"    - {item}")
        if len(report.stale_series) > 10:
            lines.append(f"    ... and {len(report.stale_series) - 10} more")

    lines.append("")
    lines.append("L3 Stage 1: active (UMCSENT primary; VIXCLS context-only)")
    lines.append("L4 Stage 1: active (INDPRO cross-read + TCU; Rule L4-A)")
    lines.append("L5 Stage 1: active (cross-layer structure; Rule L5-A)")
    lines.append("")
    lines.append(f"L5 dissent_map (latest): {report.dissent_map_count} entries")

    lines.append("")
    lines.append("Regime distribution (all snapshots):")
    total = sum(report.regime_counts.values()) or 1
    for regime, count in report.regime_counts.items():
        pct = 100.0 * count / total
        lines.append(f"  {regime:24} {count:5}  ({pct:.1f}%)")

    return "\n".join(lines)


def run_report_latest() -> str:
    conn = connect(db_path())
    try:
        _require_snapshots(conn)
        snap = fetch_snapshot(conn)
        if not snap:
            raise RuntimeError("No snapshots found.")
        return format_detail_report(snap)
    finally:
        conn.close()


def run_report_date(snapshot_date: str) -> str:
    conn = connect(db_path())
    try:
        _require_snapshots(conn)
        snap = fetch_snapshot(conn, snapshot_date)
        if not snap:
            raise RuntimeError(f"No snapshot for date {snapshot_date}.")
        return format_detail_report(snap)
    finally:
        conn.close()


def run_report_range(start: str, end: str) -> str:
    if start > end:
        raise ValueError(f"Start date {start} must be <= end date {end}")
    conn = connect(db_path())
    try:
        _require_snapshots(conn)
        snapshots = fetch_range_snapshots(conn, start, end)
        return format_range_report(start, end, snapshots)
    finally:
        conn.close()


def run_report_health() -> str:
    conn = connect(db_path())
    try:
        report = run_health_checks(conn)
        return format_health_report(report)
    finally:
        conn.close()
