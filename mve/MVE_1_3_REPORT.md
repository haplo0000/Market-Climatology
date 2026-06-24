# MVE 1.3 Report

**Generated:** 2026-06-23 22:39 UTC  
**Config version:** 1.3  
**Database:** `C:\Users\haplo\OneDrive\Desktop\Trading Systems\Market-Model\mve\data\mve.sqlite`  
**Unit:** Quarter-end L1 stress snapshot → L2 deterioration over next 2 quarters  
**Train through:** 2018-12-31  
**Holdout from:** 2019-01-01  
**Backfill from:** 1986-01-01  

> MVE 1.3 tests state infrastructure only — not six-layer validation, recursive learning, or trading edge.

## Verdict

### `proceed_phase_2`


## Stress Quarter Counts (Tier 0)

| Split | Stress quarters | Gate |
|-------|-----------------|------|
| Train | **31** | ≥ 25 |
| Holdout | **9** | ≥ 8 |
| Tier 0 | **PASS** | |

Full quarter panel: 132 train / 28 holdout rows.

## Primary Test — Holdout Stress Quarters

| Metric | Train | Holdout |
|--------|-------|---------|
| N (stress quarters) | 31 | 9 |
| Model hit rate | 1.000 | **1.000** |
| Persistence hit rate | 0.516 | **0.556** |
| Lift (model − persistence) | 0.484 | **0.444** |

### Year-block bootstrap (holdout stress quarters)

| Statistic | Value |
|-----------|-------|
| Δ (actual) | 0.444 |
| One-sided bootstrap p (H₀: Δ ≤ 0) | **0.0037** |
| 95% bootstrap CI for Δ | [0.143, 1.000] |
| Replicates | 10000 |
| Naive binomial p (report only) | 0.0020 |

**Tier 1 notes:**

- Tier 1 primary holdout gate passed.

## Secondary Test — Clustered Logistic (Full Holdout Quarter Panel)

Model: `logit(model_hit) ~ L1_stress + L2_slowdown + L2_contraction` with cluster-robust SE by calendar year.

| Split | N | β₁ (L1_stress) | SE | p-value | Converged |
|-------|---|----------------|-----|---------|-----------|
| Train (descriptive) | 132 | 0.0000 | nan | 1.0000 | False |
| **Holdout (Tier 2)** | 28 | **0.0000** | nan | **1.0000** | False |

**Tier 2 notes:**

- Holdout clustered logistic did not converge.

## Redundancy Matrix (Tier 3)

**Mean |ρ| (off-diagonal):** 0.180  
**Max pair |ρ|:** 0.229  

| | L1 | L2 | L6 |
|---|----|----|-----|
| L1 | 1.000 | 0.229 | 0.172 |
| L2 | 0.229 | 1.000 | 0.138 |
| L6 | 0.172 | 0.138 | 1.000 |

## Gate Summary

| Tier | Result |
|------|--------|
| 0 — Data adequacy | PASS |
| 1 — Block bootstrap (primary) | PASS |
| 2 — Clustered logistic (secondary) | FAIL |

## Method Notes

- Thresholds unchanged from MVE 1.1.
- MVE 1.2 regime-interval design cancelled.
- Legacy onset episodes retained in DB for historical comparison only.

