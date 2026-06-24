"""MVE 1.3 inference: year-block bootstrap and clustered logistic."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

import numpy as np
import pandas as pd
import statsmodels.api as sm
from scipy import stats


@dataclass
class BootstrapResult:
    delta: float
    p_value: float
    replicates: int
    ci_low: float
    ci_high: float


@dataclass
class LogisticResult:
    beta_l1_stress: float
    se: float
    p_value: float
    converged: bool
    n_obs: int


def block_bootstrap_delta(
    stress_holdout: pd.DataFrame,
    replicates: int = 10_000,
    seed: int = 42,
) -> BootstrapResult:
    """Year-block bootstrap on holdout stress quarters: Δ = model − persistence."""
    if stress_holdout.empty:
        return BootstrapResult(0.0, 1.0, replicates, 0.0, 0.0)

    by_year: dict[int, pd.DataFrame] = {
        int(y): grp for y, grp in stress_holdout.groupby("calendar_year")
    }
    years = list(by_year.keys())
    if not years:
        return BootstrapResult(0.0, 1.0, replicates, 0.0, 0.0)

    actual_delta = float(stress_holdout["model_hit"].mean() - stress_holdout["persistence_hit"].mean())
    rng = np.random.default_rng(seed)
    deltas = np.empty(replicates)
    for i in range(replicates):
        sampled_years = rng.choice(years, size=len(years), replace=True)
        parts = [by_year[int(y)] for y in sampled_years]
        sample = pd.concat(parts, ignore_index=True)
        deltas[i] = sample["model_hit"].mean() - sample["persistence_hit"].mean()

    p_value = float(np.mean(deltas <= 0.0))
    ci_low, ci_high = np.percentile(deltas, [2.5, 97.5])
    return BootstrapResult(
        delta=actual_delta,
        p_value=p_value,
        replicates=replicates,
        ci_low=float(ci_low),
        ci_high=float(ci_high),
    )


def naive_binomial_p(hits: int, n: int) -> float:
    if n == 0:
        return 1.0
    return float(stats.binomtest(hits, n=n, p=0.5, alternative="greater").pvalue)


def clustered_logistic_holdout(holdout_panel: pd.DataFrame) -> LogisticResult:
    """
    logit(Y) ~ L1_stress + L2_slowdown + L2_contraction
    Cluster-robust SE by calendar year.
    """
    if holdout_panel.empty or len(holdout_panel) < 5:
        return LogisticResult(0.0, float("nan"), 1.0, False, len(holdout_panel))

    df = holdout_panel.copy()
    df["l2_slowdown"] = (df["l2_phase_at_anchor"] == "slowdown").astype(int)
    df["l2_contraction"] = (df["l2_phase_at_anchor"] == "contraction").astype(int)
    y = df["model_hit"].astype(float)
    X = sm.add_constant(
        df[["l1_stress", "l2_slowdown", "l2_contraction"]].astype(float),
        has_constant="add",
    )
    groups = df["calendar_year"].astype(int)

    try:
        model = sm.Logit(y, X)
        result = model.fit(disp=0, cov_type="cluster", cov_kwds={"groups": groups})
        beta = float(result.params["l1_stress"])
        se = float(result.bse["l1_stress"])
        p_val = float(result.pvalues["l1_stress"])
        return LogisticResult(
            beta_l1_stress=beta,
            se=se,
            p_value=p_val,
            converged=bool(result.mle_retvals.get("converged", True)),
            n_obs=len(df),
        )
    except Exception:
        return LogisticResult(0.0, float("nan"), 1.0, False, len(df))
