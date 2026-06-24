# MVE 1.1 Report

**Generated:** 2026-06-23 21:05 UTC  
**Config version:** 1.1  
**Database:** `C:\Users\haplo\OneDrive\Desktop\Trading Systems\Market-Model\mve\data\mve.sqlite`  
**Train through:** 2018-12-31  
**Holdout from:** 2019-01-01  

## Changes in 1.1

- Replaced `BAMLH0A0HYM2` HY OAS with `BAA10Y` (Moody's Baa − 10Y Treasury) as `credit_stress`.
- Removed L1 all-input gate; rules evaluate on available signals; missing inputs reduce confidence.
- Rule thresholds and scoring gates unchanged from MVE 1.0.

## Primary Edge — L1 → L2 Episode Counts

| Split | Episodes |
|-------|----------|
| Train | **15** |
| Holdout | **6** |
| **Total** | **21** |

Gate requires ≥ 50 train and ≥ 30 holdout episodes (unchanged).

## L1 → L2 Hit Rate vs Persistence

| Split | N | Model hit rate | Persistence baseline | Lift |
|-------|---|----------------|----------------------|------|
| Train | 15 | 1.000 | 0.600 | 0.400 |
| Holdout | 6 | 0.833 | 0.667 | 0.167 |

**Holdout gate status (unchanged gates):**

- Binomial p=0.1094 > 0.1 vs 0.50.

## L1 Confidence Distribution

Confidence = `0.4 + 0.4 × (present_inputs / 3)` where inputs are NFCI, credit_stress, yield_curve.

| Confidence bucket | Days |
|-------------------|------|
| 0.40–0.50 | 1 |
| 0.50–0.65 | 0 |
| 0.65–0.80 | 4 |
| 0.80–1.00 | 5396 |

**L1 snapshot days:** 5401  

### L1 phase distribution

| Phase | Days | % |
|-------|------|---|
| contraction | 17 | 0.3% |
| expansion | 3998 | 74.0% |
| late_cycle | 1386 | 25.7% |

## Credit Stress Data Coverage

| Field | Value |
|-------|-------|
| Series | BAA10Y (`credit_stress`) |
| From 2005-01-01 | 2005-01-03 → 2026-06-22 |
| Observations | 5366 |

## Redundancy Matrix (phase numeric encoding)

**Mean |ρ| (off-diagonal):** 0.278  

| | L1 | L2 | L6 |
|---|----|----|-----|
| L1 | 1.000 | 0.306 | 0.306 |
| L2 | 0.306 | 1.000 | 0.222 |
| L6 | 0.306 | 0.222 | 1.000 |

## All Edges — Episode Summary

**Total episodes (all edges):** 33  

| Edge | Split | N | Model hit rate | Persistence | Lift |
|------|-------|---|----------------|-------------|------|
| L1_L2 | holdout | 6 | 0.833 | 0.667 | 0.167 |
| L1_L2 | train | 15 | 1.000 | 0.600 | 0.400 |
| L1_L6 | train | 1 | 1.000 | 1.000 | 0.000 |
| L2_L6 | holdout | 1 | 0.000 | 0.000 | 0.000 |
| L2_L6 | train | 10 | 0.400 | 0.600 | -0.200 |

## Interpretation

MVE 1.1 fixes the L1 instrumentation gaps identified in `docs/EPISODE_ANALYSIS.md`: continuous credit-stress history and partial-input rule evaluation. Thresholds and gates were not relaxed; any change in episode counts reflects better observability of the pre-registered rules, not a redesign of the hypothesis.

