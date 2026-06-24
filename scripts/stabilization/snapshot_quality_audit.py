"""Read-only snapshot quality audit for Stabilization Phase."""

from __future__ import annotations

import json
import sqlite3
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from umsm.snapshot.episodes import EPISODES
from umsm.snapshot.report import run_health_checks
from umsm.snapshot.staleness import staleness_band


def run_audit(db_path: Path) -> dict:
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    try:
        health = run_health_checks(conn)
        latest = conn.execute(
            "SELECT snapshot_date, staleness_map FROM system_snapshots ORDER BY snapshot_date DESC LIMIT 1"
        ).fetchone()

        staleness_dist: dict[str, int] = {}
        if latest:
            sm = json.loads(latest["staleness_map"])
            for code in ("L1", "L2", "L3", "L4", "L5", "L6"):
                hours = (sm.get(code) or {}).get("hours")
                band = staleness_band(hours if isinstance(hours, (int, float)) else None)
                staleness_dist[code] = band

        episode_coverage = []
        for ep in EPISODES:
            row = conn.execute(
                "SELECT 1 FROM system_snapshots WHERE snapshot_date = ?",
                (ep.primary_date,),
            ).fetchone()
            episode_coverage.append(
                {
                    "id": ep.episode_id,
                    "primary_date": ep.primary_date,
                    "snapshot_present": row is not None,
                }
            )

        missing_eps = [e for e in episode_coverage if not e["snapshot_present"]]

        return {
            "health_ok": health.ok,
            "health_status": "HEALTHY" if health.ok and not health.warnings else ("DEGRADED" if health.ok else "UNHEALTHY"),
            "snapshot_count": health.snapshot_count,
            "latest_snapshot_date": health.latest_snapshot_date,
            "missing_snapshots": health.missing_snapshots,
            "incomplete_layer_dates": health.incomplete_layer_dates,
            "isolation_violations": health.isolation_violations,
            "issues": health.issues,
            "warnings": health.warnings,
            "latest_staleness_bands": staleness_dist,
            "episode_coverage": episode_coverage,
            "episodes_missing_snapshot": missing_eps,
            "episodes_covered": len(episode_coverage) - len(missing_eps),
            "episodes_total": len(episode_coverage),
        }
    finally:
        conn.close()


if __name__ == "__main__":
    print(json.dumps(run_audit(ROOT / "data" / "umsm.sqlite"), indent=2))
