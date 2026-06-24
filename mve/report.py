"""Generate MVE_REPORT.md with verdict and tightened gates."""

from __future__ import annotations

import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import yaml
from scipy import stats

from paths import resolve_project_path
from transitions import redundancy_matrix, summarize_edges


def load_config(config_path: str | Path) -> dict[str, Any]:
    with open(config_path, encoding="utf-8") as f:
        return yaml.safe_load(f)


def _binom_p(hits: int, n: int) -> float:
    if n == 0:
        return 1.0
    result = stats.binomtest(hits, n=n, p=0.5, alternative="greater")
    return float(result.pvalue)


def _edge_stats(conn: sqlite3.Connection, edge_key: str, split: str) -> dict[str, Any]:
    row = conn.execute(
        """
        SELECT COUNT(*) AS n,
               SUM(model_hit) AS hits,
               AVG(model_hit) AS model_hit_rate,
               AVG(persistence_hit) AS persistence_hit_rate
        FROM transition_episodes
        WHERE edge_key = ? AND split = ?
        """,
        (edge_key, split),
    ).fetchone()
    n = int(row["n"] or 0)
    hits = int(row["hits"] or 0)
    return {
        "n": n,
        "hits": hits,
        "model_hit_rate": float(row["model_hit_rate"] or 0.0),
        "persistence_hit_rate": float(row["persistence_hit_rate"] or 0.0),
        "lift": float((row["model_hit_rate"] or 0.0) - (row["persistence_hit_rate"] or 0.0)),
        "binom_p": _binom_p(hits, n),
    }


def determine_verdict(
    cfg: dict[str, Any],
    primary_train: dict[str, Any],
    primary_holdout: dict[str, Any],
    mean_abs_rho: float,
    corr_mat: Any,
    l1_l6_holdout: dict[str, Any],
    primary_holdout_pass: bool,
) -> tuple[str, list[str]]:
    gates = cfg["gates"]
    reasons: list[str] = []

    if primary_train["n"] < gates["train_min_episodes_primary"]:
        reasons.append(
            f"Train episodes ({primary_train['n']}) < {gates['train_min_episodes_primary']} for primary edge."
        )
        return "insufficient_power", reasons

    if primary_holdout["n"] < gates["holdout_min_episodes_primary"]:
        reasons.append(
            f"Holdout episodes ({primary_holdout['n']}) < {gates['holdout_min_episodes_primary']} for primary edge."
        )
        return "insufficient_power", reasons

    # Kill A (MVE_CRITIQUE): high redundancy + primary fail + low L6 lift
    max_pair_rho = 0.0
    for i in corr_mat.index:
        for j in corr_mat.columns:
            if i != j:
                max_pair_rho = max(max_pair_rho, abs(float(corr_mat.loc[i, j])))

    primary_fail = not primary_holdout_pass
    l6_lift = l1_l6_holdout["lift"]
    kill = (
        mean_abs_rho > gates["redundancy_kill_mean_rho"]
        and primary_fail
        and l6_lift < gates["l6_incremental_lift_min"]
    )
    if kill:
        reasons.append(
            "Kill A: mean |ρ| > {:.2f}, primary holdout failed, L1→L6 lift {:.3f} < {:.3f}.".format(
                gates["redundancy_kill_mean_rho"],
                l6_lift,
                gates["l6_incremental_lift_min"],
            )
        )
        return "redesign_mve", reasons

    if primary_holdout_pass:
        if mean_abs_rho > gates["independence_mean_rho_max"]:
            reasons.append(
                f"Primary passed but mean |ρ|={mean_abs_rho:.3f} > {gates['independence_mean_rho_max']} — proceed with caution."
            )
        if max_pair_rho > gates["pair_rho_kill"]:
            reasons.append(
                f"Pair |ρ| up to {max_pair_rho:.3f} > {gates['pair_rho_kill']} — document redundancy."
            )
        reasons.append("Primary edge L1→L2 passed holdout gates.")
        return "proceed_phase_2", reasons

    reasons.append("Primary edge L1→L2 did not pass holdout gates.")
    return "redesign_mve", reasons


def evaluate_primary_holdout(cfg: dict[str, Any], stats_h: dict[str, Any]) -> tuple[bool, list[str]]:
    gates = cfg["gates"]
    notes: list[str] = []
    ok = True

    if stats_h["model_hit_rate"] <= gates["primary_hit_rate_min"]:
        ok = False
        notes.append(
            f"Holdout hit rate {stats_h['model_hit_rate']:.3f} <= {gates['primary_hit_rate_min']}."
        )
    if stats_h["model_hit_rate"] <= stats_h["persistence_hit_rate"]:
        ok = False
        notes.append("Holdout did not beat persistence baseline.")
    if stats_h["binom_p"] > gates["primary_binomial_p_max"]:
        ok = False
        notes.append(
            f"Binomial p={stats_h['binom_p']:.4f} > {gates['primary_binomial_p_max']} vs 0.50."
        )
    if ok:
        notes.append("All primary holdout gates satisfied.")
    return ok, notes


def generate_report(config_path: str | Path, db_path: str | Path | None = None) -> Path:
    cfg = load_config(config_path)
    db_path = db_path or resolve_project_path(cfg["paths"]["sqlite_db"])
    report_cfg = cfg.get("paths", {}).get("report", "mve/MVE_REPORT.md")
    report_path = resolve_project_path(report_cfg)

    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row

    primary_key = cfg["meta"]["primary_edge"]
    primary_train = _edge_stats(conn, primary_key, "train")
    primary_holdout = _edge_stats(conn, primary_key, "holdout")
    l1_l6_holdout = _edge_stats(conn, "L1_L6", "holdout")

    summary = summarize_edges(conn)
    corr_mat, mean_abs_rho = redundancy_matrix(conn, config_path)

    primary_pass, primary_notes = evaluate_primary_holdout(cfg, primary_holdout)
    verdict, verdict_reasons = determine_verdict(
        cfg,
        primary_train,
        primary_holdout,
        mean_abs_rho,
        corr_mat,
        l1_l6_holdout,
        primary_pass,
    )

    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    lines: list[str] = [
        "# MVE Report",
        "",
        f"**Generated:** {now}  ",
        f"**Database:** `{db_path}`  ",
        f"**Train through:** {cfg['meta']['train_end']}  ",
        f"**Holdout from:** {cfg['meta']['holdout_start']}  ",
        f"**Primary edge (gated):** {cfg['transitions'][primary_key]['label']}  ",
        "",
        "## Verdict",
        "",
        f"### `{verdict}`",
        "",
    ]
    for r in verdict_reasons:
        lines.append(f"- {r}")
    lines.extend(
        [
            "",
            "> This run does not falsify the UMSM premise. Verdicts are: "
            "`proceed_phase_2`, `redesign_mve`, or `insufficient_power` only.",
            "",
            "## Primary Edge — Holdout Gate (no partial credit)",
            "",
        ]
    )
    for n in primary_notes:
        lines.append(f"- {n}")

    lines.extend(
        [
            "",
            "| Split | N | Hits | Hit rate | Persistence | Lift | Binomial p |",
            "|-------|---|------|----------|-------------|------|------------|",
            (
                f"| Train | {primary_train['n']} | {primary_train['hits']} | "
                f"{primary_train['model_hit_rate']:.3f} | {primary_train['persistence_hit_rate']:.3f} | "
                f"{primary_train['lift']:.3f} | {primary_train['binom_p']:.4f} |"
            ),
            (
                f"| Holdout | {primary_holdout['n']} | {primary_holdout['hits']} | "
                f"{primary_holdout['model_hit_rate']:.3f} | {primary_holdout['persistence_hit_rate']:.3f} | "
                f"{primary_holdout['lift']:.3f} | {primary_holdout['binom_p']:.4f} |"
            ),
            "",
            "## All Edges — Transition Hit Rates",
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
            "## Persistence Comparison",
            "",
            "Persistence predicts the target layer phase at window end equals phase at episode onset. "
            "Model predicts target enters pre-registered state set within lag window. "
            "Gate requires model holdout hit rate to exceed persistence on the primary edge.",
            "",
            "## Exploratory Edges (not gated)",
            "",
            "- L1 → L6 and L2 → L6 are reported for context only.",
            "",
            "## Next Steps",
            "",
        ]
    )

    if verdict == "proceed_phase_2":
        lines.append("- Authorize Phase 2 **state infrastructure** (ingestion, snapshots, six-layer path).")
        lines.append("- Do not treat this as validation of recursive learning or trading edge.")
    elif verdict == "insufficient_power":
        lines.append("- Extend sample, adjust episode detection, or widen train window.")
        lines.append("- Re-run backfill; do not change gates without documenting rationale.")
    else:
        lines.append("- Revise state rules, lag windows, or layer scope in `config.yaml`.")
        lines.append("- Re-run full pipeline; one failed run is not premise falsification.")

    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    conn.close()
    return report_path


if __name__ == "__main__":
    root = Path(__file__).resolve().parent
    path = generate_report(root / "config.yaml")
    print(f"Wrote {path}")
