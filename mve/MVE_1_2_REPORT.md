# MVE 1.2 Report — Pre-Implementation Episode Estimate

**Status:** Estimate only — generated before MVE 1.2 code implementation  
**Generated:** 2026-06-23 21:25 UTC  
**Methodology:** Regime-interval episodes (contiguous L1 stress spells, 63-day refractory)  
**History:** 1986-01-01 → present (simulated L1 with frozen 1.1 rules; BAA10Y, NFCI, T10Y2Y bootstrapped from FRED CSV)  
**Split:** train ≤ 2018-12-31, holdout ≥ 2019-01-01  

## Purpose

MVE 1.1 produced **15 train / 6 holdout** L1 → L2 episodes under **onset-only** detection (2005–present). MVE 1.2 proposes extended history (from 1986) and **regime-interval** units. This report records **expected episode counts** before implementation.

## Episode Unit Definition (Planned)

1. L1 stress = `{late_cycle, contraction}` (thresholds unchanged from 1.1).
2. Identify contiguous stress **spells** on the daily calendar.
3. One episode per spell; anchor = first day of spell.
4. **Refractory:** ignore a new spell if it begins within **63 calendar days** of the prior spell's end.
5. L1 → L2 scoring window unchanged: lag 90–270 days.

## Expected Episode Counts (Summary)

| Split | MVE 1.1 (actual) | 1.2 onset-only (est.) | **1.2 regime-interval 63d (est.)** | Gate |
|-------|------------------|----------------------|--------------------------------------|------|
| **Train** | 15 | 25 | **8** | ≥ 50 |
| **Holdout** | 6 | 6 | **4** | ≥ 30 |
| **Total** | 21 | 31 | **12** | — |

### Interpretation

**Expected under planned 1.2 regime-interval (63-day refractory):** **8 train / 4 holdout** (12 total) — **below** both gates (50 train / 30 holdout).

The **63-day refractory materially reduces** episode counts versus onset-only. With full 1986+ history, onset-only would yield **25 train / 6 holdout** (31 total); regime-interval collapses that to **8 / 4** because many historical stress clusters (1998, 2005–2007, 2008–2009) contain **multiple contiguous spells** separated by brief expansion gaps (<63 days). Those secondary spells are dropped under the planned refractory rule.

| Lever | Train Δ vs MVE 1.1 | Holdout |
|-------|-------------------|---------|
| Extend history 2005 → 1986 (onset-only) | +10 (15 → 25) | unchanged (6) |
| Add 63d refractory (on top of 1986 history) | −17 (25 → 8) | −2 (6 → 4) |

**Holdout remains the binding constraint** even under onset-only extended history (6 vs gate 30). Extended history alone does not fix holdout power.

Quarter-end diagnostic units (`docs/MVE_1_2_PLAN.md`) remain necessary for N ≥ 50 unless the refractory rule is revised before implementation (e.g., merge gaps <5 days instead of suppressing spells within 63 days).

## Comparison: Onset-Only vs Regime-Interval (1986+ Simulated)

| Metric | Onset-only | Regime-interval (63d) |
|--------|------------|------------------------|
| Train episodes | 25 | 8 |
| Holdout episodes | 6 | 4 |
| Total episodes | 31 | 12 |
| Contiguous stress spells | 31 | 31 |

## L1 State Summary (1986+ Simulated)

| Phase | Days | % of calendar |
|-------|------|---------------|
| contraction | 47 | 0.5% |
| expansion | 7567 | 74.5% |
| late_cycle | 2545 | 25.1% |

**Stress dwell days (late_cycle + contraction):** 2592 (25.5% of calendar)  
**Train calendar days:** 8280  
**Holdout calendar days:** 1879  

## Refractory Sensitivity (Train / Holdout)

| Refractory gap | Train | Holdout | Total |
|----------------|-------|---------|-------|
| 0 (pure onset per spell) | 25 | 6 | 31 |
| 63 days | 8 | 4 | 12 |
| 90 days | 4 | 4 | 8 |

## Historical Stress Spells (Train Period, Regime-Interval Anchors)

| Anchor date | Split |
|-------------|-------|
| 1987-04-13 | train |
| 1990-08-13 | train |
| 1998-05-27 | train |
| 1998-10-13 | train |
| 2000-02-03 | train |
| 2005-12-28 | train |
| 2006-06-08 | train |
| 2007-08-20 | train |

## Caveats

- **Simulation, not pipeline output:** L1 phases recomputed from point-in-time observations with frozen 1.1 rules. BAA10Y, NFCI, and T10Y2Y extended to 1986 via FRED public CSV; release lags match `config.yaml` (1d / 3d / 1d). 1986–2004 price calendar padded from BAA10Y trading days where SPX rows were missing.
- **Thresholds frozen** — no tuning to target N ≥ 50.
- Episode **hit rates not estimated** here — count-only pre-check.
- Final counts may differ slightly after full 1.2 ingest and leakage audit.

## Next Step

Implement MVE 1.2 per `docs/MVE_1_2_PLAN.md`; replace this estimate section with **actual** regime-interval results and append hit-rate / persistence / redundancy metrics.

---

*Reference: `docs/MVE_1_2_PLAN.md`, `mve/MVE_1_1_REPORT.md`.*
