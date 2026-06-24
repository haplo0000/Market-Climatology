# MVE 1.3 Design Plan

**Status:** Design only — no code  
**Date:** 2026-06-23  
**Supersedes:** MVE 1.2 regime-interval approach (do **not** implement 1.2 as originally planned)

---

## Why MVE 1.2 Is Cancelled

The MVE 1.2 count pre-check (`mve/MVE_1_2_REPORT.md`) showed:

| Approach | Train | Holdout |
|----------|-------|---------|
| MVE 1.1 onset-only (2005+) | 15 | 6 |
| Extended history onset-only (1986+) | 25 | 6 |
| **Planned regime-interval + 63d refractory** | **8** | **4** |

The regime-interval design **reduces** power versus onset-only. The frozen **50 train / 30 holdout** episode gates were calibrated for a unit that does not exist at sufficient frequency in US credit–macro history. Continuing would either (a) fail forever, or (b) invite threshold tuning — both unacceptable.

MVE 1.3 changes the **unit of observation** and **inference method**, not the premise or thresholds.

---

## Core Premise (Unchanged)

> Slow subsystem layer states exist, and **state in one layer contains information about future state in another layer** beyond what persistence alone provides.

MVE 1.3 reframes the **operational question** without abandoning this:

| MVE 1.0–1.1 framing | MVE 1.3 framing |
|----------------------|-----------------|
| “Does an L1 **transition event** predict an L2 transition within 90–270 days?” | “Does **L1 credit stress at a fixed calendar anchor** predict **future L2 macro deterioration** over the next 1–2 quarters?” |

Both test **L1 → L2 cross-layer prediction**. Neither tests price direction, threshold optimization, or layer fusion. L1 and L2 remain independently estimated from their own inputs.

---

## 1. Proposed Unit of Observation

### Primary unit: **Quarter-end stress snapshot** (recommended)

| Field | Definition |
|-------|------------|
| **Anchor date** | Last trading day of each calendar quarter in the sample |
| **Inclusion** | Quarter included in the **stress test set** if L1 ∈ `{late_cycle, contraction}` on the anchor date (frozen 1.1 rules) |
| **Model outcome** | **Hit = 1** if L2 ∈ `{slowdown, contraction}` on **any** day in the forward window |
| **Forward window** | **Next 2 quarters** (calendar): from anchor + 1 day through last trading day of Q+2 (~91–186 calendar days; exact bounds pre-registered in config) |
| **Persistence outcome** | **Hit = 1** if L2 phase at end of forward window equals L2 phase at anchor |
| **Split** | Train: anchor ≤ 2018-12-31; Holdout: anchor ≥ 2019-01-01 |

**Non-overlapping:** At most one anchor per quarter; forward windows overlap in calendar time but **anchors do not**. Overlap in outcomes is handled by **block inference** (§3), not by pretending observations are i.i.d.

### Secondary unit: **Full quarter panel** (same anchors, all quarters)

Every quarter-end receives a row, not only stress quarters:

| Field | Definition |
|-------|------------|
| **L1_stress** | 1 if L1 ∈ `{late_cycle, contraction}` on anchor; else 0 |
| **L2_current** | L2 phase at anchor (persistence control) |
| **Y** | 1 if L2 enters `{slowdown, contraction}` any day in forward window |

Used for **HAC/logistic regression** (§3) where non-stress quarters provide baseline rate context. Same frozen thresholds; no tuning.

### Sensitivity only (not gated): **Month-end stress snapshot**

Last trading day of each month; same forward window scaled to **2 months** (~42–62 trading days). More observations, stronger autocorrelation. Report in appendix; do not use for primary pass/fail.

---

## 2. Expected N (Train / Holdout)

Counts from **simulated L1 states** (frozen 1.1 rules, 1986–present, BAA10Y + NFCI + T10Y2Y; same methodology as `MVE_1_2_REPORT.md`):

### Quarter-end units

| Set | Train | Holdout | Total |
|-----|-------|---------|-------|
| **All quarter-ends** | 132 | 30 | 162 |
| **Stress quarter-ends** (primary test set) | **31** | **9** | **40** |
| Stress fraction of quarters | 23.5% | 30.0% | 24.7% |

### Month-end stress (sensitivity)

| Set | Train | Holdout | Total |
|-----|-------|---------|-------|
| **Stress month-ends** | 94 | 29 | 123 |

### Full quarter panel (regression)

| Set | Train rows | Holdout rows |
|-----|------------|--------------|
| All quarters | 132 | 30 |
| Stress indicator = 1 | 31 | 9 |
| Stress indicator = 0 | 101 | 21 |

### Comparison to obsolete gates

| Gate | MVE 1.1–1.2 episode gate | MVE 1.3 realistic target |
|------|--------------------------|---------------------------|
| Train | ≥ 50 events | ≥ **25** stress quarters |
| Holdout | ≥ 30 events | ≥ **8** stress quarters |

MVE 1.3 **replaces** 50/30 episode gates with stress-quarter minima and **inferential** gates (§4). Expected holdout stress N = **9** clears the proposed minimum of 8 but remains too small for naive binomial testing — block bootstrap is mandatory.

---

## 3. Statistical Test

### Primary: **Block bootstrap on holdout stress quarters**

**Statistic:** Δ = (model hit rate − persistence hit rate) on holdout stress quarters.

**Procedure:**

1. Index holdout stress quarters by **calendar year** (2019, 2020, …).
2. **Block bootstrap:** Resample years with replacement (B = 10,000 replicates); include all stress quarters from each sampled year.
3. Recompute Δ* on each replicate.
4. **One-sided p-value:** fraction of bootstrap replicates where Δ* ≤ 0.
5. **Pass:** p < **0.05** and Δ > **0** on actual holdout data.

**Why blocks:** Stress quarters within a year share macro regime (COVID 2020, 2022 tightening). Year blocks preserve within-year dependence without assuming i.i.d. quarters.

### Secondary: **Newey-West / HAC logistic on full quarter panel**

Model on **all** quarter-ends (train + holdout separately reported):

```
P(Y=1) = logit⁻¹(β₀ + β₁·L1_stress_t + β₂·L2_slowdown_t + β₃·L2_contraction_t)
```

- **Y:** L2 enters `{slowdown, contraction}` in forward window.  
- **L2 dummies:** encode persistence / baseline macro state.  
- **Inference:** Maximum likelihood with **HAC (Newey-West) standard errors**, lag = **4 quarters**, or **cluster-robust SE by year** (pre-register one; recommend cluster-by-year for transparency).  
- **Holdout pass (secondary):** β₁ > 0 with cluster p < 0.05 on holdout panel (30 rows).

**Train** result is **descriptive only** — not gated. All gate decisions on **holdout**.

### Tertiary (report only): **Binomial on holdout stress quarters**

Report naive binomial p vs 0.50 for transparency. **Do not gate** — autocorrelation makes this anti-conservative or anti-liberal depending on regime clustering.

### Persistence baseline (unchanged spirit)

Persistence asks whether L2 **stays the same** through the forward window. The model asks whether L2 **enters deterioration states**. Beating persistence means credit stress carries **incremental** information about macro **change**, not just inertia.

---

## 4. Pass / Fail Gates

### Verdict labels (unchanged)

`proceed_phase_2` | `redesign_mve` | `insufficient_power` — never `premise_falsified` on first 1.3 run.

### Tier 0 — Data adequacy (must pass to interpret tests)

| Gate | Threshold |
|------|-----------|
| Train stress quarters | N ≥ **25** |
| Holdout stress quarters | N ≥ **8** |
| History | `backfill_start` ≥ **1986-01-01** |
| Thresholds | Identical to MVE 1.1 `config.yaml` L1/L2 rules |

**Expected:** Train 31 ✓, Holdout 9 ✓.

If Tier 0 fails → `insufficient_power` (no inference).

### Tier 1 — Primary holdout gate (block bootstrap)

| # | Criterion |
|---|-----------|
| 1 | Δ (model − persistence) > **0** on holdout stress quarters |
| 2 | Block-bootstrap one-sided **p < 0.05** (year blocks, B = 10,000) |
| 3 | Model hit rate on holdout stress quarters ≥ **0.55** |

All three required for primary pass.

### Tier 2 — Secondary confirmation (full panel)

| # | Criterion |
|---|-----------|
| 1 | β₁ (L1_stress) > 0 on holdout quarter panel |
| 2 | Cluster-by-year (or HAC) **p < 0.05** |

Tier 2 is **supporting evidence**, not a substitute if Tier 1 fails narrowly.

### Tier 3 — Architecture sanity (unchanged spirit)

| # | Criterion |
|---|-----------|
| 1 | Mean off-diagonal \|ρ\| (L1, L2, L6 phase encoding) < **0.70** **or** documented lag rationale |
| 2 | No pair \|ρ\| > **0.85** without incremental L1→L2 lift on holdout |

Failure → `proceed_phase_2` with caution, not automatic kill.

### Overall verdict logic

| Outcome | Verdict |
|---------|---------|
| Tier 0 fail | `insufficient_power` |
| Tier 0 pass + Tier 1 pass | `proceed_phase_2` |
| Tier 0 pass + Tier 1 fail + Tier 2 pass | `redesign_mve` (edge weak under stress-only test but panel signal present — revise unit or L2 definition) |
| Tier 0 pass + Tier 1 fail + Tier 2 fail | `redesign_mve` |

**Explicitly retired:** train episode ≥ 50, holdout episode ≥ 30, onset-only episode counting as primary unit.

---

## 5. Exploration Summary (Design Questions)

### 5.1 Quarter-end as primary unit

**Selected.** Natural alignment with L2 monthly macro inputs; non-overlapping anchors; expected N realistic (31/9 stress quarters); forward 2Q window matches “credit leads macro by quarters” narrative without 270-day absorption (`MVE_CRITIQUE` §1.3).

### 5.2 Block bootstrap / Newey-West

**Required**, not optional. Quarter-level outcomes are serially correlated. Year-block bootstrap is primary; HAC logistic on full panel is secondary. Naive binomial is report-only.

### 5.3 Monthly vs quarterly alternatives

| Unit | Stress N (train/holdout) | Autocorrelation | Role in 1.3 |
|------|--------------------------|-----------------|-------------|
| **Quarter-end** | 31 / 9 | Moderate | **Primary gate** |
| Month-end | 94 / 29 | High | Sensitivity appendix |
| Onset / regime-interval | 25 / 6 (1986+ onset) | Low N | **Retired** |
| Semi-annual | ~16 / ~5 | Low N | Rejected |

Monthly units inflate N but **double-count** the same macro regime across adjacent months; use only with block length ≥ 1 year if ever promoted to gate.

### 5.4 Reframing the primary question

**Adopted reframing:**

> **“When L1 exhibits credit stress at quarter-end, does L2 macro state deteriorate over the next two quarters beyond what L2’s current state would predict under persistence?”**

This is **not** a pivot to price prediction or black-box ML. It is a **honest statement** of what sparse credit–macro data can support. Transition **events** are one way to test coupling; **state pressure at fixed anchors** is another — equally valid for a subsystem model, better powered, still falsifiable on holdout.

### 5.5 Preserving independent subsystem states

| Principle | How 1.3 preserves it |
|-----------|----------------------|
| L1 estimated only from credit inputs (NFCI, BAA10Y, YC) | Unchanged |
| L2 estimated only from macro inputs (UNRATE, INDPRO, CPI) | Unchanged |
| L6 not in primary gate | Unchanged |
| Cross-layer claim is **predictive**, not definitional | L1_stress is not used to compute L2 |
| Redundancy monitored | Tier 3 matrix |
| No partial credit on primary | Binary hit, binary persistence |

The test asks whether **independently defined** L1 stress **predicts** independently defined L2 outcomes — the original MVE sentence, operationalized for available data.

---

## 6. Why This Is Not Cheating or Threshold Tuning

| Concern | Response |
|---------|----------|
| “You changed the test until it passes” | Unit change is **pre-registered** in this plan **before** 1.3 code or backtest. Thresholds stay frozen at 1.1 values. Holdout (2019+) untouched. |
| “Quarter-end cherry-picks stress” | Stress set is **deterministic** from frozen rules, not optimized. Non-stress quarters remain in the panel for regression. |
| “More observations = inflated significance” | Significance uses **block bootstrap / clustered SE**, not naive binomial. |
| “Forward window was widened/narrowed to pass” | **2 quarters** is pre-registered here; not chosen post-hoc from 1.1 lag grid (90–270 days). Sensitivity: 1Q and 3Q report-only. |
| “Train peeking” | Train metrics descriptive; **all gates on holdout**. |
| “Different question than MVE 1.0” | Same layers, same directions, same persistence baseline logic — **measurement unit** changes because event counting was shown underpowered (`MVE_1_2_REPORT.md`), not because the hypothesis failed. |

---

## 7. Risk Register

| ID | Risk | Likelihood | Impact | Mitigation |
|----|------|------------|--------|------------|
| R1 | Holdout N = 9 too small for stable bootstrap | **High** | Wide p-value CI | Report bootstrap CI for Δ; Tier 2 panel (30 rows); month-end sensitivity |
| R2 | 2Q forward window still absorbs slow macro drift | Medium | Inflated hit rate | Report median days-to-hit; 1Q forward sensitivity |
| R3 | L1–L2 correlation (0.31 in 1.1) reflects shared cycle | Medium | Confound vs insight | Full-panel regression controls L2_current; report partial effect |
| R4 | 1986–1999 structural break (pre-GFC credit) | Medium | Subsample instability | Report 1990+ and 2000+ holdout-style subsamples |
| R5 | Block bootstrap year blocks too coarse with 9 quarters | Medium | Low power | Also report cluster SE on full 30-quarter holdout panel |
| R6 | Multiple testing (quarter + month + 1Q/2Q/3Q) | Medium | False positive | One primary gate; others labeled exploratory |
| R7 | Interpreted as “MVE passed = UMSM validated” | Medium | Scope creep | Report banner: **state infrastructure only**, not six-layer or learning |
| R8 | Quarter-end date choice (last trading day) | Low | Edge case | Pre-register; audit 5 random quarters |

---

## 8. Deliverables (When Code Is Authorized)

| Artifact | Purpose |
|----------|---------|
| `config.yaml` `meta.version: "1.3"` | Version bump; thresholds unchanged |
| `transitions_quarterly.py` | Quarter-end unit scoring |
| `inference.py` | Block bootstrap + clustered logistic |
| `MVE_1_3_REPORT.md` | N, Δ, bootstrap p, HAC β₁, redundancy, verdict |
| `docs/MVE_1_3_PREREG.md` | Frozen unit + gates snapshot before first run |

**Not in scope:** new layers, learning, threshold changes, L6 gate changes, episode-based 50/30 gates.

---

## 9. Decision Summary

| Item | MVE 1.3 choice |
|------|----------------|
| **Unit of observation** | Quarter-end; stress quarters primary; full panel secondary |
| **Expected N** | **31 train / 9 holdout** stress quarters; 132/30 full panel |
| **Statistical test** | Year-block bootstrap on holdout Δ (primary); clustered logistic (secondary) |
| **Pass gates** | Tier 0: N ≥ 25/8; Tier 1: Δ > 0, bootstrap p < 0.05, hit ≥ 0.55; Tier 2: β₁ > 0 |
| **Premise** | Independent L1 state predicts future L2 state beyond persistence |
| **1.2 status** | **Cancelled** — regime-interval retired |

MVE 1.3 trades **episodic rarity** for **calendar-anchored state prediction** with **honest autocorrelation-aware inference**. It seeks a statistically valid answer to whether credit stress informs future macro deterioration — not a gate engineered to reach 50 events.

---

*References: `mve/MVE_1_1_REPORT.md`, `mve/MVE_1_2_REPORT.md`, `docs/MVE_1_2_PLAN.md`, `docs/MVE_CRITIQUE.md`, `docs/EPISODE_ANALYSIS.md`.*
