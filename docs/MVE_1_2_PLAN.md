# MVE 1.2 Design Plan

**Status:** Design only — no code  
**Date:** 2026-06-23  
**Goal:** Increase statistical power for the primary edge (L1 → L2) **without changing the core premise**:

> Slow subsystem layer states exist, and cross-layer transitions predict other layer states better than persistence.

**Baseline (MVE 1.1):** 15 train / 6 holdout L1 → L2 episodes (gate: ≥50 train, ≥30 holdout). Train hit rate 1.000, holdout 0.833, persistence 0.600 / 0.667. Verdict: `insufficient_power`. Instrumentation gaps from 1.0 are fixed; the remaining bottleneck is **episode scarcity under onset-only detection**, not missing credit-stress data.

---

## Executive Recommendation

MVE 1.2 should pursue **three coordinated changes**, in priority order:

| Priority | Change | Expected N impact | Overfitting risk |
|----------|--------|-------------------|------------------|
| **P0** | Extend backfill to **1986-01-01** (BAA10Y + compatible FRED/Yahoo history) | Moderate (+10–20 train episodes, estimate) | Low |
| **P1** | Replace onset-only episodes with **regime-interval units** (one episode per contiguous L1 stress spell, refractory gap) | Moderate (reduces double-counting noise; clarifies units) | Low–medium |
| **P2** | Add **quarter-end observational windows** as a **secondary, pre-registered power diagnostic** — not the primary gate unless holdout-validated | High (likely N ≥ 50) | Medium–high |

**Do not** loosen frozen rule thresholds to reach N = 50. **Do not** add layers or learning. **Do not** lower existing gates without a written pre-registration addendum.

Granular L1/L2 states are **optional (P3)** and should be deferred unless P0–P2 still fail to produce adequate holdout-validated power.

---

## 1. Exploration: More Granular L1/L2 States

### Current design

| Layer | States | Trigger states for L1 → L2 |
|-------|--------|----------------------------|
| L1 | expansion, late_cycle, contraction | late_cycle, contraction |
| L2 | expansion, slowdown, contraction | target: slowdown, contraction |

MVE 1.1 phase mix: L1 74% expansion / 26% late_cycle / 0.3% contraction. L1 → L2 depends almost entirely on **late_cycle onsets**; contraction is too rare to matter.

### Options considered

| Option | Description | Episode impact | Verdict |
|--------|-------------|----------------|---------|
| **A. Intensity bands (metadata)** | Keep 3 phases; add `stress_intensity` ∈ {low, med, high} from pre-registered NFCI/credit_stress bands | None on episode count unless bands become triggers | **Defer** — useful for reporting, not power |
| **B. Split `late_cycle`** | `tightening` (NFCI ≥ 0, spreads elevated) vs `late_cycle` (OR-rule only) | +2–5 onsets if tightening is easier to enter | **Risky** — new thresholds |
| **C. 5-state L1 credit ladder** | expansion → watch → tightening → stress → contraction | More transitions, but 2+ new thresholds per rung | **High overfitting risk** |
| **D. L2 `recovery` state** | Add post-contraction recovery before expansion | Changes target definition; may reduce L2→target hits | **Not recommended** for 1.2 |
| **E. Finer L2 from existing inputs** | `slowdown` subtypes: labor-led vs inflation-led (UNRATE rising vs CPI > 4 only) | Does not increase L1 → L2 source episodes | **Exploratory only** |

### Recommendation

**Keep L1/L2 enum cardinality at 3 for 1.2.** The power gap is in **episode unit definition and sample length**, not in missing state labels. Adding states multiplies threshold surface area and violates the spirit of “pre-registered, not tuned.”

If granular states are pursued later (1.3+), they must be:

1. Defined from **1986–1999 calibration era** percentiles only (see §5).
2. Mapped to **coarser triggers** for the primary gate (e.g., any non-expansion L1 state).
3. Reported as **exploratory** until holdout replicates.

### Risks

- **Threshold proliferation:** Each new state implies new cutoffs → hindsight fitting (`MVE_CRITIQUE` §1.2).
- **False granularity:** More labels do not create more independent economic events.
- **Redundancy inflation:** MVE 1.1 mean |ρ| L1–L2 = 0.306; finer bucketing may raise coupling without adding information.

---

## 2. Exploration: Rolling Quarterly/Monthly Windows vs Onset-Only Episodes

### Current mechanism (onset-only)

An episode fires when L1 **enters** `{late_cycle, contraction}` from outside. Scoring uses a fixed forward window (90–270 days) for L2 target states. Dwell time inside a stress spell produces **one episode per spell entry**.

MVE 1.1: ~21 L1 → L2 episodes over 2005–2025 despite **1,386 late_cycle dwell days** — onset-only collapses sustained stress into sparse events.

### Alternative unit definitions

#### Option 2A — Regime-interval episodes (recommended primary)

| Rule | Specification |
|------|----------------|
| **Unit** | One episode per contiguous L1 stress spell (in trigger states) |
| **Refractory period** | No new episode for **63 trading days** (~1 quarter) after spell ends |
| **Anchor date** | First day of spell (same as onset) OR spell **peak** (max NFCI in spell) — **pre-register one** |
| **Scoring** | Unchanged lag window from anchor |

**Pros:** Same economic story as 1.1; avoids counting every daily re-entry; slightly cleaner spell semantics.  
**Cons:** Still sparse; alone unlikely to reach N = 50 in train.

#### Option 2B — Quarter-end stress snapshots (recommended secondary diagnostic)

| Rule | Specification |
|------|----------------|
| **Unit** | Each calendar **quarter-end** (or last trading day of quarter) where L1 ∈ `{late_cycle, contraction}` |
| **Non-overlap** | Quarters are naturally non-overlapping → one observation per quarter max |
| **Forward window** | L2 target hit within **next 2 quarters** (≈90–180 calendar days; pre-register exact days) |
| **Persistence baseline** | L2 phase at quarter-end equals L2 phase two quarters later |

**Pros:** Aligns with L2 monthly frequency; ~128 quarters in 1986–2018 train; if ~30–40% are stress quarters → **38–51 units** (plausible N ≥ 50).  
**Cons:** **Serial correlation** — adjacent quarters share macro state; naive binomial gate is anti-conservative. Requires **block bootstrap** or **Newey-West** adjustment for inference.

#### Option 2C — Monthly rolling windows

Same as 2B but monthly (~384 months in 32-year train). N easily exceeds 50.

**Cons:** Higher autocorrelation; monthly L2 state changes are sparse → many repeated L2 labels; greater overfitting and false-positive risk (`MVE_CRITIQUE` §1.3 wide windows).

#### Option 2D — Rolling daily “any day in stress”

Treat every day L1 ∈ triggers as an episode with forward window.

**Cons:** **Massive overlap** — thousands of correlated observations; binomial gate becomes meaningless. **Reject.**

### Recommendation

| Role | Mechanism |
|------|-----------|
| **Primary gate (unchanged premise)** | **2A regime-interval** on extended history — keeps onset semantics, adds refractory clarity |
| **Power diagnostic (report-only until validated)** | **2B quarter-end snapshots** — report N, hit rate, block-bootstrap p-value |
| **Reject for 1.2** | Daily rolling (2D), monthly (2C) as gate inputs |

If quarter-end diagnostics pass holdout **and** block-bootstrap p < 0.10, propose **gate addendum for 1.3** — do not silently replace the primary unit in 1.2.

### Risks

| Risk | Mitigation |
|------|------------|
| Wide lag windows absorb any slowdown (§1.3 critique) | Report **median days-to-hit**; tighten diagnostic window to 90–180 days for quarter-end unit only |
| Correlated samples inflate significance | Block bootstrap by year; require holdout replication |
| Changing unit definition = moving goalposts | Document both units in config; primary gate stays onset/interval until pre-registered amendment |
| Persistence baseline shifts with window | Recompute persistence per unit definition; never compare 1.1 and 1.2 p-values directly |

---

## 3. Exploration: Longer History (BAA10Y to 1986)

### Feasibility

| Series | History from 1986 | Notes |
|--------|-------------------|-------|
| **BAA10Y** (`credit_stress`) | **Yes** — daily from 1986-01-02 | Already chosen in 1.1; extend `backfill_start` |
| **NFCI** | Yes — weekly from ~1971 | Compatible |
| **T10Y2Y** | Yes — daily | Compatible |
| **UNRATE, INDPRO, CPI** | Yes — monthly | Compatible with release lags |
| **^GSPC (L6)** | Yes — Yahoo daily from ~1927 | L6 unchanged; snapshots need full overlap |

### Recommended split (unchanged logic, longer train pool)

| Parameter | MVE 1.1 | MVE 1.2 |
|-----------|---------|---------|
| `backfill_start` | 2005-01-01 | **1986-01-01** |
| `train_end` | 2018-12-31 | **2018-12-31** (unchanged) |
| `holdout_start` | 2019-01-01 | **2019-01-01** (unchanged) |

Train window grows from **~14 years → ~33 years**. Holdout remains a true out-of-sample slice.

### Expected episode gain (order-of-magnitude)

Historical stress episodes likely added in train:

| Era | Credit stress signal (BAA10Y / NFCI) | Expected L1 stress spells |
|-----|-------------------------------------|---------------------------|
| 1987 crash | Elevated spreads | 1–2 |
| 1990–1991 recession | NFCI spike, BAA > 4.5% | 2–3 |
| 1998 LTCM | Spread widening | 1 |
| 2000–2002 | Mild tightening cycles | 1–2 |
| 2008–2009 | Major — NFCI > 3, BAA > 6% | 2–4 |
| 2011 EU stress | Secondary | 0–1 |
| 2015–2016 | Mild | 0–1 |

**Rough estimate:** +8–15 additional train onsets vs 1.1 (15 → **23–30**). **Still below 50** under onset-only.

Extended history is **necessary but not sufficient** for the current gate.

### Risks

| Risk | Mitigation |
|------|------------|
| Structural breaks (pre/post-GFC credit markets) | Report subsample stability: 1986–1999, 2000–2008, 2009–2018 |
| Regime non-stationarity | Holdout 2019+ unchanged as honest test |
| L2 rules less valid in 1980s | Document; optional robustness excluding pre-1990 |
| Point-in-time for vintage macro | Keep release lags; audit 20 dates including 1987, 1990, 2008 |

---

## 4. Exploration: Can L1 → L2 Reach N ≥ 50 Without Overfitting?

### Honest assessment

| Approach | Est. train N | Reach 50? | Overfitting risk |
|----------|--------------|-----------|------------------|
| MVE 1.1 onset-only, 2005–2018 | 15 | No | Low |
| + Extend to 1986 | ~23–30 | Unlikely | Low |
| + Regime-interval (2A) | ~23–30 (similar) | Unlikely | Low |
| + Quarter-end units (2B), 1986–2018 | ~35–55 | **Plausible** | Medium |
| + Loosen thresholds | 50+ | Yes | **High — prohibited** |
| + Monthly units | 80+ | Yes | **High** |
| + More L1 states | Variable | Uncertain | High |

**Conclusion:** N ≥ 50 **without threshold tuning** is **unlikely** under the current onset-only primary unit, even with 1986 history. It is **plausible** under quarter-end observational units with extended history — but that requires **stricter inference** (block bootstrap), not the naive binomial gate alone.

### What counts as overfitting (reject)

- Adjusting `hy_spread_min`, `nfci_min`, or unemployment cutoffs until train N ≥ 50.
- Choosing monthly vs quarterly based on which hits the gate.
- Adding L1 states until holdout hit rate peaks on train.
- Narrowing lag window after observing failures.

### What does not count as overfitting (accept)

- Extending sample to longest **common** history available at pre-registered series.
- Changing **episode unit** with pre-registered definition before any 1.2 backtest.
- Reporting quarter-end diagnostics **separately** from the primary gate.

### Train vs holdout tradeoff

MVE 1.1 holdout already shows **6 episodes** (gate needs 30). Power increases must improve **both** splits. Quarter-end units on 2019–2025 holdout (~24 quarters) might yield ~6–8 stress quarters — still far from 30 holdout gate.

**Implication:** Even if train reaches N = 50, **holdout N = 30 may remain the binding constraint** unless the unit definition produces more independent holdout events (2020, 2022–2023 stress). Plan must report holdout N explicitly.

---

## 5. Exploration: Pre-Registered Thresholds vs Tuning

### Current thresholds (frozen since MVE 1.0)

| Rule | Threshold | Economic anchor |
|------|-----------|-----------------|
| L1 contraction | NFCI ≥ 0.5 AND (BAA ≥ 6.0 OR YC ≤ −0.25) | Crisis-level spreads + tight financial conditions |
| L1 late_cycle | NFCI ≥ 0 OR BAA ≥ 4.5 OR YC ≤ 0 | Chicago Fed “positive NFCI = tighter than average” |
| L2 contraction | UNRATE ≥ 6.5 AND rising | Recession labor market |
| L2 slowdown | UNRATE rising OR INDPRO falling OR CPI YoY > 4 | Broad slowdown proxy |

These were **not derived from a 1986–2018 calibration** — they embed conventional round numbers. That is acceptable if **locked before 1.2 backtest** and documented.

### Pre-registration protocol for 1.2

| Step | Action |
|------|--------|
| 1 | Publish `MVE_1_2_PLAN.md` and **`config_1_2.yaml` threshold block identical to 1.1** before code |
| 2 | Add **calibration-era metadata** only: record 1986–1999 distribution of BAA10Y, NFCI, YC for audit — **do not change cutoffs** |
| 3 | If thresholds fail coverage (e.g., BAA never ≥ 6 in era X), document as **structural limit**, not retune |
| 4 | One allowed amendment path: **validation-era refinement (2000–2008 only)** → test on 2009–2018 → confirm on 2019+ holdout — max **one** iteration (`MVE_CRITIQUE` §7) |
| 5 | Prohibit “power targeting” — no adjustment whose stated goal is N ≥ 50 |

### Alternative pre-registration styles (future, not 1.2 gate)

| Style | When to use |
|-------|-------------|
| **Literature-anchored** | Cite source for each cutoff (Fed, Chicago Fed NFCI documentation) |
| **Percentile-frozen** | 75th/90th percentile of 1986–1999 only, rounded to 1 decimal, never updated |
| **Round-number** | Current approach — simplest, already locked |

**Recommendation for 1.2:** **Keep round-number thresholds unchanged.** Add calibration-era **documentation tables** in the report, not new cutoffs.

### BAA10Y vs legacy HY thresholds

BAA10Y and HY OAS are not identical scales but both are percentage spreads. MVE 1.1 showed BAA ≥ 6.0 **does** fire (17 contraction days). Thresholds remain valid on BAA10Y without retuning — pre-register that **6.0 and 4.5 refer to `credit_stress` (BAA10Y) units**, not HY OAS.

---

## 6. Recommended MVE 1.2 Change Package

### In scope

| ID | Change | Config / code touch |
|----|--------|---------------------|
| **1.2-01** | `backfill_start: 1986-01-01` | `meta` |
| **1.2-02** | Re-ingest all FRED + Yahoo from 1986 | ingest |
| **1.2-03** | Regime-interval episodes with **63-day refractory** | `transitions` schema |
| **1.2-04** | Quarter-end snapshot module (parallel scoring table) | new `transitions_quarterly` |
| **1.2-05** | Block-bootstrap p-value for quarter-end diagnostic | `report_1_2` |
| **1.2-06** | Subsample stability table (1986–99 / 00–08 / 09–18 / 19+) | report |
| **1.2-07** | Median days-to-L2-hit metric | report |
| **1.2-08** | Threshold audit appendix (1986–1999 distributions) | report |

### Out of scope

- New layers (L3–L5)
- Learning / recursive loops
- Threshold changes to hit N = 50
- Lowering gates (`train_min_episodes_primary: 50` unchanged)
- Partial credit on primary edge
- L6 rule changes

### Episode scoring (primary unit — regime-interval)

```
1. Detect L1 stress spells (contiguous days in {late_cycle, contraction})
2. Episode anchor = first day of spell
3. Refractory: ignore new spell if previous stress spell ended < 63 days ago
4. Score L1→L2 with existing lag_min=90, lag_max=270
5. Split assignment unchanged (train ≤ 2018-12-31, holdout ≥ 2019-01-01)
```

### Episode scoring (diagnostic — quarter-end)

```
1. For each calendar quarter-end T where L1 ∈ {late_cycle, contraction}
2. Model hit: L2 ∈ {slowdown, contraction} any day in (T+1d, T+180d]
3. Persistence hit: L2 phase at T+180d equals L2 phase at T
4. Block bootstrap: resample years with replacement, 10,000 replicates
5. Report only — does not determine proceed/redesign until pre-registered for 1.3
```

---

## 7. Risk Register

| ID | Risk | Likelihood | Impact | Mitigation |
|----|------|------------|--------|------------|
| R1 | Train N still < 50 after 1.2 | **High** for primary unit | Gate fails again | Report quarter-end diagnostic; propose gate amendment for 1.3 with bootstrap |
| R2 | Holdout N still < 30 | **High** | Cannot pass regardless of train | Document; consider longer holdout only via pre-registered walk-forward (not in 1.2) |
| R3 | Train hit rate 1.0 collapses on holdout | Medium | `redesign_mve` | Already 83% holdout; monitor with more episodes |
| R4 | Quarter-end units inflate false positives | Medium | Phase 2 false start | Block bootstrap; stricter diagnostic p-value |
| R5 | 1986–1999 subsample behaves differently | Medium | Unstable edge | Subsample tables in report |
| R6 | L1–L2 redundancy exceeds 0.70 | Medium | Caution flag | Already 0.306 in 1.1; monitor — expected coupling |
| R7 | Wide lag window makes quarter-end hits trivial | Medium | Inflated hit rate | Report median time-to-hit; optional 90–180 diagnostic window |
| R8 | Researcher tunes unit definition after seeing N | Medium | Invalid pre-registration | Freeze `MVE_1_2_PLAN.md` before code; version config |
| R9 | Confusing 1.1 vs 1.2 results | Low | Bad decisions | Separate report `MVE_1_2_REPORT.md`; no retroactive edits to 1.1 |

---

## 8. Success Criteria for MVE 1.2

### Primary (unchanged gates)

| Criterion | Threshold |
|-----------|-----------|
| Train episodes (L1 → L2, regime-interval) | ≥ 50 |
| Holdout episodes | ≥ 30 |
| Holdout hit rate | > 0.55 |
| Holdout vs persistence | Model > persistence |
| Binomial p (holdout) | < 0.10 |

**Expected outcome:** Primary gate **may still fail** on episode count; 1.2 is an honest power attempt, not a guaranteed pass.

### Diagnostic (new in 1.2 report)

| Metric | Purpose |
|--------|---------|
| Quarter-end train N | Assess power ceiling |
| Block-bootstrap p (quarter-end, holdout) | Conservative significance |
| Median days from L1 stress to L2 hit | Timing falsifiability |
| Subsample hit rates | Stability |
| 1986–1999 threshold coverage | Pre-registration audit |

### Verdict labels (unchanged)

`proceed_phase_2` | `redesign_mve` | `insufficient_power` — never `premise_falsified` on first 1.2 run.

---

## 9. Implementation Sequence (When Code Is Authorized)

1. Branch `mve-1.2`; bump `meta.version` to `"1.2"`.
2. Extend ingest backfill; verify row counts per series from 1986.
3. Recompute L1/L2/L6 states (rules unchanged).
4. Implement regime-interval episode detector; re-score primary edge.
5. Implement quarter-end diagnostic scorer (parallel table).
6. Add block-bootstrap and subsample reporting.
7. Generate `MVE_1_2_REPORT.md`; leave `MVE_1_1_REPORT.md` immutable.
8. Leakage audit on 20 dates including 1987-10, 1990-08, 2008-09, 2020-03.

---

## 10. Decision Summary

| Question | Answer |
|----------|--------|
| More granular L1/L2 states? | **Defer** — not the binding constraint; high threshold risk |
| Rolling windows vs onset-only? | **Adopt regime-interval primary + quarter-end diagnostic** |
| History to 1986? | **Yes** — BAA10Y and FRED inputs support it |
| N ≥ 50 without overfitting? | **Unlikely on primary unit alone; plausible on quarter-end diagnostic with bootstrap** |
| Pre-registered thresholds? | **Keep 1.1 cutoffs; document calibration era; prohibit power targeting** |

MVE 1.2 increases power by **observing more history** and **counting stress at appropriate frequency**, not by weakening the hypothesis or tuning rules to the gate. If the primary unit still fails N ≥ 50 after 1.2, the honest next step is a **pre-registered gate amendment for 1.3** (block-bootstrap quarter-end as co-primary), not threshold relaxation.

---

*References: `mve/MVE_1_1_REPORT.md`, `docs/EPISODE_ANALYSIS.md`, `docs/MVE_CRITIQUE.md`, `mve/config.yaml`.*
