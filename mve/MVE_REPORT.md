# MVE Report

**Generated:** 2026-06-23 21:05 UTC  
**Database:** `C:\Users\haplo\OneDrive\Desktop\Trading Systems\Market-Model\mve\data\mve.sqlite`  
**Train through:** 2018-12-31  
**Holdout from:** 2019-01-01  
**Primary edge (gated):** L1 → L2  

## Verdict

### `insufficient_power`

- Train episodes (15) < 50 for primary edge.

> This run does not falsify the UMSM premise. Verdicts are: `proceed_phase_2`, `redesign_mve`, or `insufficient_power` only.

## Primary Edge — Holdout Gate (no partial credit)

- Binomial p=0.1094 > 0.1 vs 0.50.

| Split | N | Hits | Hit rate | Persistence | Lift | Binomial p |
|-------|---|------|----------|-------------|------|------------|
| Train | 15 | 15 | 1.000 | 0.600 | 0.400 | 0.0000 |
| Holdout | 6 | 5 | 0.833 | 0.667 | 0.167 | 0.1094 |

## All Edges — Transition Hit Rates

| Edge | Split | N | Model hit rate | Persistence | Lift |
|------|-------|---|----------------|-------------|------|
| L1_L2 | holdout | 6 | 0.833 | 0.667 | 0.167 |
| L1_L2 | train | 15 | 1.000 | 0.600 | 0.400 |
| L1_L6 | train | 1 | 1.000 | 1.000 | 0.000 |
| L2_L6 | holdout | 1 | 0.000 | 0.000 | 0.000 |
| L2_L6 | train | 10 | 0.400 | 0.600 | -0.200 |

## Redundancy Matrix (phase numeric encoding)

**Mean |ρ| (off-diagonal):** 0.278  

| | L1 | L2 | L6 |
|---|----|----|-----|
| L1 | 1.000 | 0.306 | 0.306 |
| L2 | 0.306 | 1.000 | 0.222 |
| L6 | 0.306 | 0.222 | 1.000 |

## Persistence Comparison

Persistence predicts the target layer phase at window end equals phase at episode onset. Model predicts target enters pre-registered state set within lag window. Gate requires model holdout hit rate to exceed persistence on the primary edge.

## Exploratory Edges (not gated)

- L1 → L6 and L2 → L6 are reported for context only.

## Next Steps

- Extend sample, adjust episode detection, or widen train window.
- Re-run backfill; do not change gates without documenting rationale.
