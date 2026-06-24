"""Generate MVE_1_1_REPORT.md — post 1.1 instrumentation metrics."""

from __future__ import annotations

import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pandas as pd
import yaml

from paths import resolve_project_path
from report import _edge_stats, evaluate_primary_holdout
from transitions import redundancy_matrix, summarize_edges


def load_config(config_path: str | Path) -> dict[str, Any]:
    with open(config_path, encoding="utf-8") as f:
        return yaml.safe_load(f)


def _confidence_distribution(conn: sqlite3.Connection) -> pd.DataFrame:
    df = pd.read_sql_query(
        """
        SELECT confidence FROM daily_states WHERE layer = 'L1'
        ORDER BY confidence
        """,
        conn,
    )
    if df.empty:
        return pd.DataFrame()

    conf = df["confidence"]
    bins = [0.0, 0.5, 0.65, 0.8, 1.01]
    labels = ["0.40–0.50", "0.50–0.65", "0.65–0.80", "0.80–1.00"]
    bucket = pd.cut(conf, bins=bins, labels=labels, right=False)
    dist = bucket.value_counts().sort_index()
    return dist


def _l1_phase_summary(conn: sqlite3.Connection) -> pd.Series:
    return pd.read_sql_query(
        """
        SELECT phase, COUNT(*) AS n
        FROM daily_states
        WHERE layer = 'L1'
        GROUP BY phase
        ORDER BY phase
        """,
        conn,
    ).set_index("phase")["n"]


def _credit_stress_coverage(conn: sqlite3.Connection, backfill_start: str) -> dict[str, Any]:
    row = conn.execute(
        """
        SELECT MIN(observation_date) AS min_d, MAX(observation_date) AS max_d, COUNT(*) AS n
        FROM observations
        WHERE series_key = 'credit_stress' AND observation_date >= ?
        """,
        (backfill_start,),
    ).fetchone()
    return {
        "min_date": row["min_d"],
        "max_date": row["max_d"],
        "count": int(row["n"] or 0),
    }


def generate_report_1_1(config_path: str | Path, db_path: str | Path | None = None) -> Path:
    cfg = load_config(config_path)
    db_path = db_path or resolve_project_path(cfg["paths"]["sqlite_db"])
    report_path = resolve_project_path(cfg["paths"].get("report_1_1", "mve/MVE_1_1_REPORT.md"))

    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row

    primary_key = cfg["meta"]["primary_edge"]
    primary_train = _edge_stats(conn, primary_key, "train")
    primary_holdout = _edge_stats(conn, primary_key, "holdout")
    primary_pass, primary_notes = evaluate_primary_holdout(cfg, primary_holdout)

    summary = summarize_edges(conn)
    corr_mat, mean_abs_rho = redundancy_matrix(conn, config_path)
    conf_dist = _confidence_distribution(conn)
    l1_phases = _l1_phase_summary(conn)
    credit_cov = _credit_stress_coverage(conn, cfg["meta"]["backfill_start"])

    total_primary = primary_train["n"] + primary_holdout["n"]
    all_episodes = conn.execute("SELECT COUNT(*) AS c FROM transition_episodes").fetchone()["c"]

    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    lines: list[str] = [
        "# MVE 1.1 Report",
        "",
        f"**Generated:** {now}  ",
        f"**Config version:** {cfg['meta']['version']}  ",
        f"**Database:** `{db_path}`  ",
        f"**Train through:** {cfg['meta']['train_end']}  ",
        f"**Holdout from:** {cfg['meta']['holdout_start']}  ",
        "",
        "## Changes in 1.1",
        "",
        "- Replaced `BAMLH0A0HYM2` HY OAS with `BAA10Y` (Moody's Baa − 10Y Treasury) as `credit_stress`.",
        "- Removed L1 all-input gate; rules evaluate on available signals; missing inputs reduce confidence.",
        "- Rule thresholds and scoring gates unchanged from MVE 1.0.",
        "",
        "## Primary Edge — L1 → L2 Episode Counts",
        "",
        "| Split | Episodes |",
        "|-------|----------|",
        f"| Train | **{primary_train['n']}** |",
        f"| Holdout | **{primary_holdout['n']}** |",
        f"| **Total** | **{total_primary}** |",
        "",
        f"Gate requires ≥ {cfg['gates']['train_min_episodes_primary']} train and "
        f"≥ {cfg['gates']['holdout_min_episodes_primary']} holdout episodes (unchanged).",
        "",
        "## L1 → L2 Hit Rate vs Persistence",
        "",
        "| Split | N | Model hit rate | Persistence baseline | Lift |",
        "|-------|---|----------------|----------------------|------|",
        (
            f"| Train | {primary_train['n']} | {primary_train['model_hit_rate']:.3f} | "
            f"{primary_train['persistence_hit_rate']:.3f} | {primary_train['lift']:.3f} |"
        ),
        (
            f"| Holdout | {primary_holdout['n']} | {primary_holdout['model_hit_rate']:.3f} | "
            f"{primary_holdout['persistence_hit_rate']:.3f} | {primary_holdout['lift']:.3f} |"
        ),
        "",
        "**Holdout gate status (unchanged gates):**",
        "",
    ]
    for note in primary_notes:
        lines.append(f"- {note}")

    lines.extend(
        [
            "",
            "## L1 Confidence Distribution",
            "",
            "Confidence = `0.4 + 0.4 × (present_inputs / 3)` where inputs are NFCI, credit_stress, yield_curve.",
            "",
            "| Confidence bucket | Days |",
            "|-------------------|------|",
        ]
    )
    for label, count in conf_dist.items():
        lines.append(f"| {label} | {int(count)} |")

    l1_total = int(l1_phases.sum()) if not l1_phases.empty else 0
    lines.extend(
        [
            "",
            f"**L1 snapshot days:** {l1_total}  ",
            "",
            "### L1 phase distribution",
            "",
            "| Phase | Days | % |",
            "|-------|------|---|",
        ]
    )
    for phase, n in l1_phases.items():
        pct = 100.0 * n / l1_total if l1_total else 0.0
        lines.append(f"| {phase} | {int(n)} | {pct:.1f}% |")

    lines.extend(
        [
            "",
            "## Credit Stress Data Coverage",
            "",
            f"| Field | Value |",
            f"|-------|-------|",
            f"| Series | BAA10Y (`credit_stress`) |",
            f"| From {cfg['meta']['backfill_start']} | {credit_cov['min_date']} → {credit_cov['max_date']} |",
            f"| Observations | {credit_cov['count']} |",
            "",
            "## Redundancy Matrix (phase numeric encoding)",
            "",
            f"**Mean |ρ| (off-diagonal):** {mean_abs_rho:.3f}  ",
            "",
            "| | L1 | L2 | L6 |",
            "|---|----|----|-----|",
        ]
    )
    for idx in corr_mat.index:
        lines.append(
            f"| {idx} | {corr_mat.loc[idx, 'L1']:.3f} | {corr_mat.loc[idx, 'L2']:.3f} | {corr_mat.loc[idx, 'L6']:.3f} |"
        )

    lines.extend(
        [
            "",
            "## All Edges — Episode Summary",
            "",
            f"**Total episodes (all edges):** {all_episodes}  ",
            "",
            "| Edge | Split | N | Model hit rate | Persistence | Lift |",
            "|------|-------|---|----------------|-------------|------|",
        ]
    )
    for _, row in summary.iterrows():
        lines.append(
            f"| {row['edge_key']} | {row['split']} | {int(row['n'])} | "
            f"{row['model_hit_rate']:.3f} | {row['persistence_hit_rate']:.3f} | {row['lift_vs_persistence']:.3f} |"
        )

    lines.extend(
        [
            "",
            "## Interpretation",
            "",
            "MVE 1.1 fixes the L1 instrumentation gaps identified in `docs/EPISODE_ANALYSIS.md`: "
            "continuous credit-stress history and partial-input rule evaluation. "
            "Thresholds and gates were not relaxed; any change in episode counts reflects "
            "better observability of the pre-registered rules, not a redesign of the hypothesis.",
            "",
        ]
    )

    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    conn.close()
    return report_path


if __name__ == "__main__":
    root = Path(__file__).resolve().parent
    path = generate_report_1_1(root / "config.yaml")
    print(f"Wrote {path}")
