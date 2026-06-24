"""SystemSnapshot composer — primary Phase 2A artifact."""

from __future__ import annotations

import json
import sqlite3
import uuid
from dataclasses import dataclass, field
from typing import Any

from umsm.config import db_path, load_umsm_config
from umsm.db.connection import connect
from umsm.db.migrate import get_migration_status
from umsm.snapshot.graph_seed import seed_interaction_graph
from umsm.snapshot.regime import classify_regime


def _dissent_map_from_state(state: dict[str, Any]) -> list[dict[str, Any]]:
    return list(state.get("dissent_pairs") or [])

LAYER_ACTIVE = {
    "L1": ("active", True),
    "L2": ("active", True),
    "L3": ("active", True),
    "L4": ("active", True),
    "L5": ("active", True),
    "L6": ("active", True),
}


def _staleness_flag(hours: float | None) -> str:
    if hours is None or hours >= 9999:
        return "missing"
    if hours > 168:
        return "stale"
    return "ok"


def _layer_entry(row: sqlite3.Row) -> dict[str, Any]:
    state = json.loads(row["state_data"])
    layer_code = row["layer_code"]
    status, active = LAYER_ACTIVE[layer_code]
    entry: dict[str, Any] = {
        "layer_id": row["layer_id"],
        "layer_code": layer_code,
        "active": active,
        "status": status,
        "state_data": state,
        "confidence": row["state_confidence"],
        "staleness_hours": row["staleness_hours"],
        "estimator_version": row["estimator_version"],
        "field": state.get("field"),
        "phase": state.get("phase"),
    }
    if layer_code == "L5":
        entry["l5_status"] = "active"
    return entry


def compose_snapshot_for_date(
    snapshot_date: str,
    layers: list[sqlite3.Row],
    *,
    snap_cfg: dict[str, Any],
) -> dict[str, Any]:
    layer_entries = [_layer_entry(r) for r in sorted(layers, key=lambda r: r["layer_id"])]

    l1_phase = next((e["phase"] for e in layer_entries if e["layer_code"] == "L1"), "expansion")
    l2_phase = next((e["phase"] for e in layer_entries if e["layer_code"] == "L2"), "expansion")
    regime_code, regime_confidence = classify_regime(l1_phase or "expansion", l2_phase or "expansion")

    staleness_map = {
        e["layer_code"]: {
            "hours": e["staleness_hours"],
            "flag": _staleness_flag(e["staleness_hours"]),
        }
        for e in layer_entries
    }

    interaction_graph = seed_interaction_graph()
    interaction_graph["regime_code"] = regime_code
    interaction_graph["regime_confidence"] = regime_confidence

    l5_entry = next((e for e in layer_entries if e["layer_code"] == "L5"), None)
    dissent_map: list[dict[str, Any]] = []
    if l5_entry:
        dissent_map = _dissent_map_from_state(l5_entry.get("state_data") or {})

    l5_status = snap_cfg.get("l5_status_field", "active")

    return {
        "snapshot_id": str(uuid.uuid4()),
        "snapshot_date": snapshot_date,
        "as_of": snapshot_date,
        "hypothesis_id": snap_cfg["hypothesis_id"],
        "layer_states": layer_entries,
        "interaction_graph": interaction_graph,
        "staleness_map": staleness_map,
        "dissent_map": dissent_map,
        "l5_status": l5_status,
        "snapshot_version": snap_cfg["version"],
        "metadata": {
            "platform_version": load_umsm_config()["meta"]["version"],
            "phase": load_umsm_config()["meta"]["phase"],
            "regime_code": regime_code,
            "regime_confidence": regime_confidence,
            "active_layers": [e["layer_code"] for e in layer_entries if e["active"]],
            "stub_layers": [e["layer_code"] for e in layer_entries if not e["active"]],
        },
    }


def _group_layer_states(conn: sqlite3.Connection) -> dict[str, list[sqlite3.Row]]:
    rows = conn.execute(
        """
        SELECT layer_id, layer_code, as_of, state_data, state_confidence,
               staleness_hours, estimator_version
        FROM layer_states
        ORDER BY as_of, layer_id
        """
    ).fetchall()
    grouped: dict[str, list[sqlite3.Row]] = {}
    for row in rows:
        grouped.setdefault(row["as_of"], []).append(row)
    return grouped


def persist_snapshot(conn: sqlite3.Connection, snapshot: dict[str, Any]) -> None:
    conn.execute(
        """
        INSERT INTO system_snapshots (
            snapshot_id, snapshot_date, as_of, hypothesis_id,
            layer_states, interaction_graph, staleness_map,
            dissent_map, l5_status, snapshot_version
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(snapshot_date) DO UPDATE SET
            snapshot_id = excluded.snapshot_id,
            as_of = excluded.as_of,
            hypothesis_id = excluded.hypothesis_id,
            layer_states = excluded.layer_states,
            interaction_graph = excluded.interaction_graph,
            staleness_map = excluded.staleness_map,
            dissent_map = excluded.dissent_map,
            l5_status = excluded.l5_status,
            snapshot_version = excluded.snapshot_version,
            created_at = datetime('now')
        """,
        (
            snapshot["snapshot_id"],
            snapshot["snapshot_date"],
            snapshot["as_of"],
            snapshot["hypothesis_id"],
            json.dumps(snapshot["layer_states"]),
            json.dumps(snapshot["interaction_graph"]),
            json.dumps(snapshot["staleness_map"]),
            json.dumps(snapshot["dissent_map"]),
            snapshot["l5_status"],
            snapshot["snapshot_version"],
        ),
    )


@dataclass
class BuildResult:
    snapshots_written: int = 0
    dates_skipped: int = 0


def build_all_snapshots(conn: sqlite3.Connection) -> BuildResult:
    snap_cfg = load_umsm_config()["snapshot"]
    grouped = _group_layer_states(conn)
    if not grouped:
        raise RuntimeError("No layer states found. Run: python -m umsm layers build")

    conn.execute("DELETE FROM system_snapshots")
    written = 0
    skipped = 0

    for snapshot_date in sorted(grouped.keys()):
        layers = grouped[snapshot_date]
        if len(layers) != 6:
            skipped += 1
            continue
        snapshot = compose_snapshot_for_date(snapshot_date, layers, snap_cfg=snap_cfg)
        persist_snapshot(conn, snapshot)
        written += 1

    conn.commit()
    return BuildResult(snapshots_written=written, dates_skipped=skipped)


def fetch_snapshot(conn: sqlite3.Connection, snapshot_date: str | None = None) -> dict[str, Any] | None:
    if snapshot_date:
        row = conn.execute(
            "SELECT * FROM system_snapshots WHERE snapshot_date = ?",
            (snapshot_date,),
        ).fetchone()
    else:
        row = conn.execute(
            "SELECT * FROM system_snapshots ORDER BY snapshot_date DESC LIMIT 1"
        ).fetchone()
    if not row:
        return None
    interaction_graph = json.loads(row["interaction_graph"])
    return {
        "snapshot_id": row["snapshot_id"],
        "snapshot_date": row["snapshot_date"],
        "as_of": row["as_of"],
        "hypothesis_id": row["hypothesis_id"],
        "layer_states": json.loads(row["layer_states"]),
        "interaction_graph": interaction_graph,
        "staleness_map": json.loads(row["staleness_map"]),
        "dissent_map": json.loads(row["dissent_map"]),
        "l5_status": row["l5_status"],
        "snapshot_version": row["snapshot_version"],
        "created_at": row["created_at"],
        "metadata": {
            "regime_code": interaction_graph.get("regime_code"),
            "regime_confidence": interaction_graph.get("regime_confidence"),
        },
    }


def _require_ready(conn: sqlite3.Connection) -> None:
    status = get_migration_status(conn, db_exists=True)
    if not status.initialized:
        raise RuntimeError("Database not initialized. Run: python -m umsm db init")
    count = conn.execute("SELECT COUNT(*) FROM layer_states").fetchone()[0]
    if count == 0:
        raise RuntimeError("No layer states found. Run: python -m umsm layers build")


def run_snapshot_build() -> BuildResult:
    path = db_path()
    conn = connect(path)
    try:
        _require_ready(conn)
        return build_all_snapshots(conn)
    finally:
        conn.close()


def run_fetch_snapshot(snapshot_date: str | None = None) -> dict[str, Any] | None:
    conn = connect(db_path())
    try:
        return fetch_snapshot(conn, snapshot_date)
    finally:
        conn.close()


def format_snapshot_summary(snapshot: dict[str, Any]) -> str:
    meta = snapshot.get("metadata") or {}
    ig = snapshot.get("interaction_graph") or {}
    regime = ig.get("regime_code") or meta.get("regime_code", "n/a")
    regime_conf = ig.get("regime_confidence") or meta.get("regime_confidence")

    lines = [
        f"SystemSnapshot {snapshot['snapshot_date']}",
        f"  id:          {snapshot['snapshot_id']}",
        f"  version:     {snapshot['snapshot_version']}",
        f"  hypothesis:  {snapshot['hypothesis_id']}",
        f"  regime:      {regime} (conf={regime_conf})",
        f"  l5_status:   {snapshot['l5_status']}",
        "",
        "  Layers:",
    ]
    for layer in snapshot["layer_states"]:
        flag = "active" if layer.get("active") else layer.get("status", "stub")
        lines.append(
            f"    {layer['layer_code']} [{flag:11}] "
            f"{layer.get('field')}={layer.get('phase')} "
            f"conf={layer.get('confidence')}"
        )
    lines.append(f"  edges:       {len(ig.get('edges', []))} (seed, no learning)")
    dissent = snapshot.get("dissent_map") or []
    lines.append(f"  dissent:     {len(dissent)} pair(s)")
    return "\n".join(lines)
