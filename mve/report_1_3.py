"""Generate MVE_1_3_REPORT.md with tier gates and verdict."""

from __future__ import annotations

import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import yaml

from inference import block_bootstrap_delta, clustered_logistic_holdout, naive_binomial_p
from paths import resolve_project_path
from transitions import redundancy_matrix
from transitions_quarterly import load_quarterly_df, summarize_stress_quarters


def load_config(config_path: str | Path) -> dict[str, Any]:
    with open(config_path, encoding="utf-8") as f:
        return yaml.safe_load(f)


def determine_verdict_1_3(
    tier0_ok: bool,
    tier1_ok: bool,
    tier2_ok: bool,
    reasons: list[str],
) -> str:
    if not tier0_ok:
        return "insufficient_power"
    if tier1_ok:
        return "proceed_phase_2"
    if tier2_ok:
        reasons.append("Tier 1 failed but Tier 2 clustered logistic passed — edge weak under stress-only test.")
        return "redesign_mve"
    reasons.append("Tier 1 and Tier 2 failed on holdout.")
    return "redesign_mve"


def generate_report_1_3(config_path: str | Path, db_path: str | Path | None = None) -> Path:
    cfg = load_config(config_path)
    db_path = db_path or resolve_project_path(cfg["paths"]["sqlite_db"])
    report_path = resolve_project_path(cfg["paths"].get("report_1_3", "mve/MVE_1_3_REPORT.md"))
    gates = cfg["gates_1_3"]

    conn = sqlite3.connect(str(db_path))
    conn.row_factory = sqlite3.Row

    df = load_quarterly_df(conn)
    stress = df[df["l1_stress"] == 1]
    train_stress = stress[stress["split"] == "train"]
    holdout_stress = stress[stress["split"] == "holdout"]
    holdout_panel = df[df["split"] == "holdout"]

    summary = summarize_stress_quarters(df)
    train_row = summary[summary["split"] == "train"].iloc[0]
    holdout_row = summary[summary["split"] == "holdout"].iloc[0]

    n_train = int(train_row["n"])
    n_holdout = int(holdout_row["n"])
    model_train = float(train_row["model_hit_rate"])
    pers_train = float(train_row["persistence_hit_rate"])
    model_holdout = float(holdout_row["model_hit_rate"])
    pers_holdout = float(holdout_row["persistence_hit_rate"])
    delta_holdout = float(holdout_row["lift"])

    bootstrap = block_bootstrap_delta(
        holdout_stress,
        replicates=int(gates["bootstrap_replicates"]),
    )
    naive_p = naive_binomial_p(int(holdout_stress["model_hit"].sum()), n_holdout)

    log_holdout = clustered_logistic_holdout(holdout_panel)
    log_train = clustered_logistic_holdout(df[df["split"] == "train"])

    corr_mat, mean_abs_rho = redundancy_matrix(conn, config_path)
    max_pair_rho = max(
        abs(float(corr_mat.loc[i, j]))
        for i in corr_mat.index
        for j in corr_mat.columns
        if i != j
    )

    reasons: list[str] = []

    tier0_ok = (
        n_train >= gates["train_min_stress_quarters"]
        and n_holdout >= gates["holdout_min_stress_quarters"]
        and cfg["meta"]["backfill_start"] <= "1986-01-01"
    )
    if n_train < gates["train_min_stress_quarters"]:
        reasons.append(
            f"Train stress quarters ({n_train}) < {gates['train_min_stress_quarters']}."
        )
    if n_holdout < gates["holdout_min_stress_quarters"]:
        reasons.append(
            f"Holdout stress quarters ({n_holdout}) < {gates['holdout_min_stress_quarters']}."
        )

    tier1_ok = (
        tier0_ok
        and delta_holdout > 0
        and bootstrap.p_value < gates["bootstrap_p_max"]
        and model_holdout >= gates["primary_hit_rate_min"]
    )
    tier1_notes: list[str] = []
    if delta_holdout <= 0:
        tier1_notes.append(f"Holdout Δ = {delta_holdout:.3f} ≤ 0.")
    if bootstrap.p_value >= gates["bootstrap_p_max"]:
        tier1_notes.append(
            f"Bootstrap p = {bootstrap.p_value:.4f} ≥ {gates['bootstrap_p_max']}."
        )
    if model_holdout < gates["primary_hit_rate_min"]:
        tier1_notes.append(
            f"Holdout hit rate {model_holdout:.3f} < {gates['primary_hit_rate_min']}."
        )
    if tier1_ok:
        tier1_notes.append("Tier 1 primary holdout gate passed.")

    tier2_ok = (
        tier0_ok
        and log_holdout.converged
        and log_holdout.beta_l1_stress > 0
        and log_holdout.p_value < gates["logistic_cluster_p_max"]
    )
    tier2_notes: list[str] = []
    if not log_holdout.converged:
        tier2_notes.append("Holdout clustered logistic did not converge.")
    elif log_holdout.beta_l1_stress <= 0:
        tier2_notes.append(f"β₁(L1_stress) = {log_holdout.beta_l1_stress:.4f} ≤ 0.")
    elif log_holdout.p_value >= gates["logistic_cluster_p_max"]:
        tier2_notes.append(
            f"Cluster p = {log_holdout.p_value:.4f} ≥ {gates['logistic_cluster_p_max']}."
        )
    else:
        tier2_notes.append("Tier 2 clustered logistic passed on holdout panel.")

    tier3_notes: list[str] = []
    if mean_abs_rho >= gates["independence_mean_rho_max"]:
        tier3_notes.append(
            f"Mean |ρ| = {mean_abs_rho:.3f} ≥ {gates['independence_mean_rho_max']} — proceed with caution."
        )
    if max_pair_rho > gates["pair_rho_kill"] and delta_holdout <= 0:
        tier3_notes.append(
            f"Pair |ρ| up to {max_pair_rho:.3f} > {gates['pair_rho_kill']} without holdout lift."
        )

    verdict = determine_verdict_1_3(tier0_ok, tier1_ok, tier2_ok, reasons)

    now = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    lines: list[str] = [
        "# MVE 1.3 Report",
        "",
        f"**Generated:** {now}  ",
        f"**Config version:** {cfg['meta']['version']}  ",
        f"**Database:** `{db_path}`  ",
        f"**Unit:** Quarter-end L1 stress snapshot → L2 deterioration over next {cfg['quarterly']['forward_quarters']} quarters  ",
        f"**Train through:** {cfg['meta']['train_end']}  ",
        f"**Holdout from:** {cfg['meta']['holdout_start']}  ",
        f"**Backfill from:** {cfg['meta']['backfill_start']}  ",
        "",
        "> MVE 1.3 tests state infrastructure only — not six-layer validation, recursive learning, or trading edge.",
        "",
        "## Verdict",
        "",
        f"### `{verdict}`",
        "",
    ]
    for r in reasons:
        lines.append(f"- {r}")

    lines.extend(
        [
            "",
            "## Stress Quarter Counts (Tier 0)",
            "",
            "| Split | Stress quarters | Gate |",
            "|-------|-----------------|------|",
            f"| Train | **{n_train}** | ≥ {gates['train_min_stress_quarters']} |",
            f"| Holdout | **{n_holdout}** | ≥ {gates['holdout_min_stress_quarters']} |",
            f"| Tier 0 | {'**PASS**' if tier0_ok else '**FAIL**'} | |",
            "",
            f"Full quarter panel: {len(df[df['split']=='train'])} train / {len(holdout_panel)} holdout rows.",
            "",
            "## Primary Test — Holdout Stress Quarters",
            "",
            "| Metric | Train | Holdout |",
            "|--------|-------|---------|",
            f"| N (stress quarters) | {n_train} | {n_holdout} |",
            f"| Model hit rate | {model_train:.3f} | **{model_holdout:.3f}** |",
            f"| Persistence hit rate | {pers_train:.3f} | **{pers_holdout:.3f}** |",
            f"| Lift (model − persistence) | {train_row['lift']:.3f} | **{delta_holdout:.3f}** |",
            "",
            "### Year-block bootstrap (holdout stress quarters)",
            "",
            f"| Statistic | Value |",
            f"|-----------|-------|",
            f"| Δ (actual) | {bootstrap.delta:.3f} |",
            f"| One-sided bootstrap p (H₀: Δ ≤ 0) | **{bootstrap.p_value:.4f}** |",
            f"| 95% bootstrap CI for Δ | [{bootstrap.ci_low:.3f}, {bootstrap.ci_high:.3f}] |",
            f"| Replicates | {bootstrap.replicates} |",
            f"| Naive binomial p (report only) | {naive_p:.4f} |",
            "",
            "**Tier 1 notes:**",
            "",
        ]
    )
    for n in tier1_notes:
        lines.append(f"- {n}")

    lines.extend(
        [
            "",
            "## Secondary Test — Clustered Logistic (Full Holdout Quarter Panel)",
            "",
            "Model: `logit(model_hit) ~ L1_stress + L2_slowdown + L2_contraction` with cluster-robust SE by calendar year.",
            "",
            "| Split | N | β₁ (L1_stress) | SE | p-value | Converged |",
            "|-------|---|----------------|-----|---------|-----------|",
            (
                f"| Train (descriptive) | {log_train.n_obs} | {log_train.beta_l1_stress:.4f} | "
                f"{log_train.se:.4f} | {log_train.p_value:.4f} | {log_train.converged} |"
            ),
            (
                f"| **Holdout (Tier 2)** | {log_holdout.n_obs} | **{log_holdout.beta_l1_stress:.4f}** | "
                f"{log_holdout.se:.4f} | **{log_holdout.p_value:.4f}** | {log_holdout.converged} |"
            ),
            "",
            "**Tier 2 notes:**",
            "",
        ]
    )
    for n in tier2_notes:
        lines.append(f"- {n}")

    lines.extend(
        [
            "",
            "## Redundancy Matrix (Tier 3)",
            "",
            f"**Mean |ρ| (off-diagonal):** {mean_abs_rho:.3f}  ",
            f"**Max pair |ρ|:** {max_pair_rho:.3f}  ",
            "",
            "| | L1 | L2 | L6 |",
            "|---|----|----|-----|",
        ]
    )
    for idx in corr_mat.index:
        lines.append(
            f"| {idx} | {corr_mat.loc[idx, 'L1']:.3f} | {corr_mat.loc[idx, 'L2']:.3f} | {corr_mat.loc[idx, 'L6']:.3f} |"
        )
    if tier3_notes:
        lines.extend(["", "**Tier 3 notes:**", ""])
        for n in tier3_notes:
            lines.append(f"- {n}")

    lines.extend(
        [
            "",
            "## Gate Summary",
            "",
            f"| Tier | Result |",
            f"|------|--------|",
            f"| 0 — Data adequacy | {'PASS' if tier0_ok else 'FAIL'} |",
            f"| 1 — Block bootstrap (primary) | {'PASS' if tier1_ok else 'FAIL'} |",
            f"| 2 — Clustered logistic (secondary) | {'PASS' if tier2_ok else 'FAIL'} |",
            "",
            "## Method Notes",
            "",
            "- Thresholds unchanged from MVE 1.1.",
            "- MVE 1.2 regime-interval design cancelled.",
            "- Legacy onset episodes retained in DB for historical comparison only.",
            "",
        ]
    )

    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    conn.close()
    return report_path


if __name__ == "__main__":
    root = Path(__file__).resolve().parent
    path = generate_report_1_3(root / "config.yaml")
    print(f"Wrote {path}")
