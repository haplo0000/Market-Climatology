"""Platform health and initialization status."""

from __future__ import annotations

import json
from pathlib import Path

from umsm.config import db_path, load_umsm_config
from umsm.db.connection import connect, table_exists
from umsm.db.migrate import MigrationStatus, expected_versions, get_migration_status


def _empty_status() -> MigrationStatus:
    expected = expected_versions()
    return MigrationStatus(
        db_exists=False,
        schema_migrations_present=False,
        applied=(),
        pending=tuple(expected),
    )


def _inspect_db(path: Path) -> tuple[MigrationStatus, int | None, dict[str, int], dict[str, int], dict[str, dict], int | None, str | None]:
    if not path.exists():
        return _empty_status(), None, {}, {}, {}, None, None

    conn = connect(path)
    try:
        status = get_migration_status(conn, db_exists=True)
        series_count = None
        obs_counts: dict[str, int] = {}
        layer_counts: dict[str, int] = {}
        latest_states: dict[str, dict] = {}
        snapshot_count = None
        latest_snapshot_date = None
        if status.initialized and table_exists(conn, "series_catalog"):
            row = conn.execute("SELECT COUNT(*) FROM series_catalog").fetchone()
            series_count = row[0] if row else 0
        if status.initialized and table_exists(conn, "observations"):
            rows = conn.execute(
                """
                SELECT series_id, COUNT(*) AS n
                FROM observations
                GROUP BY series_id
                ORDER BY series_id
                """
            ).fetchall()
            obs_counts = {r[0]: r[1] for r in rows}
        if status.initialized and table_exists(conn, "layer_states"):
            rows = conn.execute(
                """
                SELECT layer_code, COUNT(*) AS n
                FROM layer_states
                GROUP BY layer_code
                ORDER BY layer_code
                """
            ).fetchall()
            layer_counts = {r[0]: r[1] for r in rows}
            for layer_code in ("L1", "L2", "L6"):
                row = conn.execute(
                    """
                    SELECT as_of, state_data FROM layer_states
                    WHERE layer_code = ?
                    ORDER BY as_of DESC LIMIT 1
                    """,
                    (layer_code,),
                ).fetchone()
                if row:
                    st = json.loads(row[1])
                    st["as_of"] = row[0]
                    latest_states[layer_code] = st
        if status.initialized and table_exists(conn, "system_snapshots"):
            row = conn.execute("SELECT COUNT(*) FROM system_snapshots").fetchone()
            snapshot_count = row[0] if row else 0
            latest = conn.execute(
                "SELECT snapshot_date FROM system_snapshots ORDER BY snapshot_date DESC LIMIT 1"
            ).fetchone()
            latest_snapshot_date = latest[0] if latest else None
        return status, series_count, obs_counts, layer_counts, latest_states, snapshot_count, latest_snapshot_date
    finally:
        conn.close()


def format_status() -> str:
    cfg = load_umsm_config()
    db = db_path()
    expected = expected_versions()
    status, series_count, obs_counts, layer_counts, latest_states, snapshot_count, latest_snapshot_date = _inspect_db(db)

    lines = [
        "UMSM Status",
        "===========",
        f"Phase:        {cfg['meta']['phase']}",
        f"Version:      {cfg['meta']['version']}",
        f"Database:     {db}",
        f"Backfill:     {cfg['meta']['backfill_start']}",
        "",
    ]

    if not status.db_exists:
        lines.extend(
            [
                "State:        NOT INITIALIZED",
                "Reason:       Database file does not exist.",
                f"Migrations:   0/{len(expected)} applied",
                "Next step:    python -m umsm db init",
            ]
        )
        return "\n".join(lines)

    if not status.initialized:
        lines.extend(
            [
                "State:        NOT INITIALIZED",
                "Reason:       Database exists but migrations are incomplete.",
                f"Migrations:   {len(status.applied)}/{len(expected)} applied",
            ]
        )
        if status.pending:
            lines.append(f"Pending:      {', '.join(status.pending)}")
        lines.append("Next step:    python -m umsm db init")
        return "\n".join(lines)

    lines.extend(
        [
            "State:        INITIALIZED",
            f"Migrations:   {len(status.applied)}/{len(expected)} applied",
            f"Series:       {series_count} in catalog",
        ]
    )
    if obs_counts:
        total_obs = sum(obs_counts.values())
        lines.append(f"Observations: {total_obs} rows across {len(obs_counts)} series")
        for series_id, count in obs_counts.items():
            lines.append(f"  {series_id:16} {count}")
    else:
        lines.append("Observations: none (run: python -m umsm ingest)")

    price_rows = conn_price_check(db)
    if price_rows is not None:
        lines.append(f"Price (L6):   {price_rows} — spx_close only")

    if layer_counts:
        total_layers = sum(layer_counts.values())
        lines.append(f"Layer states: {total_layers} rows across {len(layer_counts)} layers")
        for layer_code in ("L1", "L2", "L3", "L4", "L5", "L6"):
            if layer_code in layer_counts:
                lines.append(f"  {layer_code:3} {layer_counts[layer_code]}")
        for layer_code in ("L1", "L2", "L6"):
            st = latest_states.get(layer_code)
            if st:
                lines.append(
                    f"  Latest {layer_code}: {st['as_of']} "
                    f"{st.get('field', '?')}={st.get('phase')} "
                    f"(conf={st.get('confidence')})"
                )
        for layer_code, label in (("L3", "placeholder"), ("L4", "placeholder"), ("L5", "stub")):
            if layer_code in layer_counts:
                lines.append(f"  {layer_code}  {label} ({layer_counts[layer_code]} rows)")
    else:
        lines.append("Layer states: none (run: python -m umsm layers build)")

    if snapshot_count is not None and snapshot_count > 0:
        lines.append(f"Snapshots:    {snapshot_count} (latest: {latest_snapshot_date})")
    else:
        lines.append("Snapshots:    none (run: python -m umsm snapshot build)")

    lines.extend(
        [
            "Note:         Use `umsm report latest` or `umsm report health` for details.",
        ]
    )
    return "\n".join(lines)


def conn_price_check(db: Path) -> str | None:
    if not db.exists():
        return None
    conn = connect(db)
    try:
        row = conn.execute(
            """
            SELECT COUNT(*)
            FROM observations o
            JOIN series_catalog s ON s.series_id = o.series_id
            WHERE s.is_price_series = 1
            """
        ).fetchone()
        non_l6 = conn.execute(
            """
            SELECT COUNT(*)
            FROM series_catalog
            WHERE is_price_series = 1 AND primary_layer_id != 6
            """
        ).fetchone()
        if non_l6 and non_l6[0] > 0:
            return "VIOLATION"
        return str(row[0]) if row else "0"
    finally:
        conn.close()


def run_status() -> int:
    print(format_status())
    return 0
