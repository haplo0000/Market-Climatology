"""Build and persist layer states for all calendar dates."""

from __future__ import annotations

import json
import sqlite3
from dataclasses import dataclass, field
from typing import Any, Callable

from umsm.config import db_path, load_layers_config, load_umsm_config
from umsm.db.connection import connect
from umsm.db.migrate import get_migration_status
from umsm.layers.l1 import estimate_l1
from umsm.layers.l2 import estimate_l2
from umsm.layers.l3 import estimate_l3
from umsm.layers.l4 import estimate_l4
from umsm.layers.l5_stub import estimate_l5
from umsm.layers.l6 import estimate_l6

ESTIMATOR_VERSION = "v1-rules-mve13"

LAYER_MAP: list[tuple[int, str, Callable[..., dict[str, Any]]]] = [
    (1, "L1", estimate_l1),
    (2, "L2", estimate_l2),
    (3, "L3", estimate_l3),
    (4, "L4", estimate_l4),
    (5, "L5", estimate_l5),
    (6, "L6", estimate_l6),
]


def load_layer_config() -> dict[str, Any]:
    cfg = load_layers_config()
    cfg["meta"] = load_umsm_config()["meta"]
    return cfg


def calendar_dates(conn: sqlite3.Connection, backfill_start: str) -> list[str]:
    """Match MVE calendar: SPX dates union credit_stress dates (pre-SPX padding)."""
    spx = {
        r[0]
        for r in conn.execute(
            """
            SELECT DISTINCT observation_date
            FROM observations
            WHERE series_id = 'spx_close' AND observation_date >= ?
            """,
            (backfill_start,),
        ).fetchall()
    }
    credit = {
        r[0]
        for r in conn.execute(
            """
            SELECT DISTINCT observation_date
            FROM observations
            WHERE series_id = 'credit_stress' AND observation_date >= ?
            """,
            (backfill_start,),
        ).fetchall()
    }
    return sorted(spx | credit)


def upsert_layer_states(conn: sqlite3.Connection, rows: list[tuple[Any, ...]]) -> int:
    conn.executemany(
        """
        INSERT INTO layer_states (
            layer_id, layer_code, as_of, state_data,
            state_confidence, staleness_hours, observation_ids, estimator_version
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?)
        ON CONFLICT(layer_id, as_of) DO UPDATE SET
            state_data = excluded.state_data,
            state_confidence = excluded.state_confidence,
            staleness_hours = excluded.staleness_hours,
            observation_ids = excluded.observation_ids,
            estimator_version = excluded.estimator_version,
            created_at = datetime('now')
        """,
        rows,
    )
    conn.commit()
    return len(rows)


@dataclass
class BuildResult:
    rows_written: int = 0
    dates_processed: int = 0
    counts_by_layer: dict[str, int] = field(default_factory=dict)
    latest: dict[str, dict[str, Any]] = field(default_factory=dict)


def _require_initialized(conn: sqlite3.Connection) -> None:
    status = get_migration_status(conn, db_exists=True)
    if not status.initialized:
        raise RuntimeError("Database not initialized. Run: python -m umsm db init")


def build_all_layer_states(conn: sqlite3.Connection) -> BuildResult:
    cfg = load_layer_config()
    backfill = cfg["meta"]["backfill_start"]
    dates = calendar_dates(conn, backfill)
    if not dates:
        raise RuntimeError("No calendar dates found. Run: python -m umsm ingest")

    rows: list[tuple[Any, ...]] = []
    for as_of in dates:
        for layer_id, layer_code, estimator in LAYER_MAP:
            state = estimator(conn, as_of, cfg)
            rows.append(
                (
                    layer_id,
                    layer_code,
                    as_of,
                    json.dumps(state),
                    float(state["confidence"]),
                    state.get("staleness_hours"),
                    None,
                    state.get("estimator_version", ESTIMATOR_VERSION),
                )
            )

    conn.execute("DELETE FROM layer_states")
    upsert_layer_states(conn, rows)

    counts = {
        row[0]: row[1]
        for row in conn.execute(
            "SELECT layer_code, COUNT(*) FROM layer_states GROUP BY layer_code ORDER BY layer_code"
        ).fetchall()
    }
    latest: dict[str, dict[str, Any]] = {}
    for layer_code in ("L1", "L2", "L3", "L6"):
        row = conn.execute(
            """
            SELECT as_of, state_data FROM layer_states
            WHERE layer_code = ?
            ORDER BY as_of DESC
            LIMIT 1
            """,
            (layer_code,),
        ).fetchone()
        if row:
            st = json.loads(row[1])
            st["as_of"] = row[0]
            latest[layer_code] = st

    return BuildResult(
        rows_written=len(rows),
        dates_processed=len(dates),
        counts_by_layer=counts,
        latest=latest,
    )


def run_build_layers() -> BuildResult:
    path = db_path()
    if not path.exists():
        raise RuntimeError("Database not initialized. Run: python -m umsm db init")
    conn = connect(path)
    try:
        _require_initialized(conn)
        obs = conn.execute("SELECT COUNT(*) FROM observations").fetchone()[0]
        if obs == 0:
            raise RuntimeError("No observations found. Run: python -m umsm ingest")
        return build_all_layer_states(conn)
    finally:
        conn.close()


def format_build_summary(result: BuildResult) -> str:
    lines = [
        "UMSM Layer States Built",
        "=======================",
        f"Dates:        {result.dates_processed}",
        f"Rows:         {result.rows_written}",
        f"Estimators:   L1/L2/L6={ESTIMATOR_VERSION}; L3=v1-rules-l3-stage1",
        "",
        "Rows by layer:",
    ]
    for layer_code in ("L1", "L2", "L3", "L4", "L5", "L6"):
        count = result.counts_by_layer.get(layer_code, 0)
        lines.append(f"  {layer_code:3} {count}")

    lines.append("")
    lines.append("Latest active layers:")
    for layer_code in ("L1", "L2", "L3", "L6"):
        st = result.latest.get(layer_code, {})
        if st:
            lines.append(
                f"  {layer_code}  {st.get('as_of', 'n/a')}  "
                f"{st.get('field', '?')}={st.get('phase')}  "
                f"conf={st.get('confidence')}"
            )
    lines.append("")
    lines.append("Stub / placeholder:")
    for layer_code in ("L4", "L5"):
        count = result.counts_by_layer.get(layer_code, 0)
        status = "placeholder" if layer_code == "L4" else "stub"
        lines.append(f"  {layer_code}  {status} ({count} rows)")
    return "\n".join(lines)
