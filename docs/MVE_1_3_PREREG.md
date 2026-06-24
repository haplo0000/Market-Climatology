# MVE 1.3 Pre-Registration Snapshot

**Frozen before first 1.3 backtest run.**  
**Date:** 2026-06-23

## Unit of observation

- **Primary:** Last trading day of each calendar quarter.
- **Stress test set:** Quarters where L1 ∈ `{late_cycle, contraction}` (frozen 1.1 rules).
- **Forward window:** Next 2 calendar quarters (through last trading day of Q+2).
- **Model hit:** L2 ∈ `{slowdown, contraction}` any day in forward window.
- **Persistence hit:** L2 phase at window end equals L2 at anchor.

## Sample split

| Parameter | Value |
|-----------|-------|
| backfill_start | 1986-01-01 |
| train_end | 2018-12-31 |
| holdout_start | 2019-01-01 |

## Thresholds

Unchanged from MVE 1.1 (`mve/config.yaml` L1/L2 rules). No tuning.

## Primary inference

- Statistic: Δ = model hit rate − persistence hit rate on **holdout stress quarters**.
- Test: Year-block bootstrap (B = 10,000), one-sided p (H₀: Δ ≤ 0).

## Secondary inference

- Full holdout quarter panel logistic: `logit(Y) ~ L1_stress + L2_slowdown + L2_contraction`.
- Cluster-robust SE by calendar year.

## Gates (1.3)

| Tier | Criterion |
|------|-----------|
| 0 | Train stress N ≥ 25; holdout stress N ≥ 8 |
| 1 | Δ > 0; bootstrap p < 0.05; holdout hit ≥ 0.55 |
| 2 | β₁(L1_stress) > 0; cluster p < 0.05 |
| 3 | Redundancy monitored (|ρ| matrix) |

## Verdict labels

`proceed_phase_2` | `redesign_mve` | `insufficient_power`

## Retired

- MVE 1.2 regime-interval episodes
- Train ≥ 50 / holdout ≥ 30 onset episode gates (for 1.3 verdict)
