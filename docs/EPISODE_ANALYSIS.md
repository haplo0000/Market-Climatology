# Episode Detection Analysis — Why Only 15 Episodes?

**Date:** 2026-06-23  
**Scope:** Read-only analysis of `mve/data/mve.sqlite` and frozen `mve/config.yaml` rules. No MVE code was modified.  
**Question:** Is the low episode count (15 total, 0 primary-edge train episodes) a property of **reality** or of **our implementation**?

---

## Executive Summary

The MVE detected **15 transition episodes** across three pre-registered edges:

| Edge | Train | Holdout | Total |
|------|-------|---------|-------|
| L1 → L2 (primary) | 0 | 4 | **4** |
| L1 → L6 | 0 | 0 | **0** |
| L2 → L6 | 10 | 1 | **11** |
| **Total** | **10** | **5** | **15** |

The verdict `insufficient_power` is driven almost entirely by **L1 → L2 train N = 0** (gate requires 50).

**Conclusion:** The bottleneck is **primarily an implementation and data-coverage artifact**, not a faithful read on how often credit stress precedes macro slowdown in the real economy. Three implementation choices interact with a partial HY spread history to make L1 nearly inert for the entire 2005–2018 train window, while L2 → L6 still produces most episodes via unemployment-based contraction onsets.

---

## 1. Which Rules Generated the Bottleneck?

### Primary bottleneck — L1 credit-cycle rules (blocks L1 → L2 and L1 → L6)

| Rule | Threshold | Empirical issue |
|------|-----------|-----------------|
| **L1 all-input gate** | `nfci`, `hy_spread`, and `yield_curve` must all be non-null before any L1 rule runs | **4,651 / 5,401 days (86%)** have `hy_spread = null` in stored L1 inputs → phase defaults to `expansion` with no rule evaluation |
| **L1 `contraction`** | `nfci ≥ 0.5` AND (`hy ≥ 6.0` OR `yc ≤ -0.25`) | **0 days** ever classified as contraction. Observed HY max = **4.61** (never reaches 6.0). No day satisfies the full conjunction even when inputs exist |
| **L1 `late_cycle`** | `nfci ≥ 0` OR `hy ≥ 4.5` OR `yc ≤ 0` | Rule can fire, but only after all three inputs exist. Produces **302 dwell days** but only **4 onset events** (see §2) |

The HY spread series in the database spans only **2023-06-26 → 2026-06-22** (785 observations). The train window ends **2018-12-31**, so **3,523 train days have null HY** and L1 is locked to `expansion` regardless of NFCI or yield-curve stress.

During the 2008 crisis (2007–2009), NFCI peaked at **3.066** (2008-12-01) but L1 remained `expansion` on all **756** days because `hy_spread` was null on every one of those days. A counterfactual check shows **628** of those days would have satisfied the `late_cycle` OR-conditions if rules had been allowed to run.

### Secondary contributor — L1 → L6 trigger set

| Rule | Issue |
|------|-------|
| `source_triggers: ["contraction"]` | L1 `contraction` is never assigned → **L1 → L6 episodes are structurally impossible** at current thresholds and data |

### Tertiary contributor — train/holdout split

All four L1 → L2 onsets fall in holdout:

| Onset date | L1 phase | Split |
|------------|----------|-------|
| 2023-06-27 | late_cycle | holdout |
| 2024-08-30 | late_cycle | holdout |
| 2024-09-06 | late_cycle | holdout |
| 2025-04-08 | late_cycle | holdout |

Even if those four episodes were valid, **primary-edge train power is zero by construction** of when L1 first became observable.

### Non-bottleneck — L2 → L6 (supplies most episodes)

L2 `contraction` rule (`unemployment ≥ 6.5` AND `unemployment_rising`) does not depend on HY spread. It produced **11** L2 → L6 episodes (10 train, 1 holdout), clustered in 2008–2014 and 2020. This edge is **not** what triggered `insufficient_power`; it actually demonstrates that episode detection works when the source layer can enter the trigger state during the train window.

---

## 2. Which State Transitions Are Too Rare?

Episode detection counts **onsets only** — a transition *into* a trigger state from outside it (`in_trigger AND NOT was_trigger`). Dwell time inside a trigger state does not create additional episodes.

### L1 transitions (entire 5,401-day sample)

| Transition | Count |
|------------|-------|
| expansion → late_cycle | **4** |
| late_cycle → expansion | **4** |
| Any involving `contraction` | **0** |

**Total L1 phase changes: 8** in ~20 years. L1 is effectively a two-state system (`expansion` ↔ `late_cycle`) confined to 2023–2025 when HY data exists.

Phase distribution:

| L1 phase | Days | % |
|----------|------|---|
| expansion | 5,099 | 94.4% |
| late_cycle | 302 | 5.6% |
| contraction | 0 | 0.0% |

The rare transition is **expansion → late_cycle** (4 events). All other L1 → * edges depend on this onset or on the never-observed contraction onset.

### L2 transitions relevant to episodes

L2 phase distribution:

| L2 phase | Days |
|----------|------|
| slowdown | 2,814 |
| expansion | 2,129 |
| contraction | 458 |

**L2 → L6** triggers on `contraction` onset only. Despite 458 contraction dwell days, only **11** contraction onsets occur because:

- Unemployment must cross **≥ 6.5%** while **rising** (monthly data, point-in-time with release lag).
- Each unemployment plateau produces one onset; re-entries after brief exits create additional onsets (2009–2014 cluster).

L2 contraction onsets:

| Date | Split |
|------|-------|
| 2008-10-21 | train |
| 2009-08-21 | train |
| 2010-03-22 | train |
| 2010-08-23 | train |
| 2010-11-22 | train |
| 2011-04-21 | train |
| 2011-06-21 | train |
| 2012-12-21 | train |
| 2013-04-22 | train |
| 2014-02-21 | train |
| 2020-04-21 | holdout |

### L6 (target layer)

L6 is not an episode source in this MVE. Its distribution (uptrend 3,497 / range 1,137 / downtrend 767 days) affects hit-rate scoring but not episode count.

---

## 3. Data Scarcity vs. Overly Strict Episode Detection?

| Factor | Classification | Evidence |
|--------|----------------|----------|
| HY spread history ends before train window | **Data scarcity** | DB min date `2023-06-26`; train ends `2018-12-31` |
| L1 all-input gate (skip rules if any input null) | **Implementation** | 1,082 days would have met `late_cycle` OR-conditions on NFCI/YC alone but stayed `expansion` due to null HY |
| L1 `contraction` HY floor 6.0 vs observed max 4.61 | **Implementation (threshold)** | `Days HY ≥ 6`: **0** across entire sample |
| Onset-only counting (not dwell) | **Implementation (detection)** | 302 `late_cycle` dwell days → 4 episodes |
| L1 → L2 lag window 90–270 days | **Implementation (design)** | Does not reduce episode count; affects scoring only |
| Train/holdout split at 2019 | **Implementation (design)** | All L1 onsets post-2019 → train N = 0 |
| Genuine rarity of credit-to-macro coupling | **Reality (partial)** | Even with full HY history, credit stress onsets would likely be **low tens per decade**, not hundreds — but not **zero** in train |

### Decomposition estimate

| Component | Approx. share of primary-edge failure |
|-----------|--------------------------------------|
| Missing HY data in train window | **~60%** — makes L1 unobservable for 2005–2018 |
| All-input gate amplifying missing HY | **~25%** — blocks NFCI/YC-only stress signals |
| Threshold / contraction never firing | **~10%** — kills L1 → L6 entirely |
| Onset-only + temporal clustering post-2019 | **~5%** — caps L1 → L2 at 4 even in holdout |

**Verdict on Q3:** Neither pure data scarcity nor pure strictness alone explains the result. The dominant interaction is **missing HY history combined with a hard all-input gate**, compounded by a **contraction threshold above the observed HY range** and **onset-only detection** that collapses 302 stress days into 4 events.

---

## 4. Episode Counts Under Looser Thresholds

Simulated by scaling rule thresholds **10%, 20%, and 30% more permissive** on L1 and L2 (methodology in §5). L6 phase series unchanged. Episode detection logic unchanged (onset-only).

| Loosening | L1 → L2 | L1 → L6 | L2 → L6 | **Total** | L1 → L2 train |
|-----------|---------|---------|---------|-----------|---------------|
| **Current (0%)** | 4 | 0 | 11 | **15** | **0** |
| **10% looser** | 5 | 0 | 15 | **20** | **0** |
| **20% looser** | 4 | 0 | 19 | **23** | **0** |
| **30% looser** | 12 | 0 | 31 | **43** | **0** |

### Interpretation

1. **Moderate threshold loosening does not fix the primary gate.** Even at 30% looser rules, **L1 → L2 train episodes remain 0** because every L1 onset still occurs after 2019 — a temporal/data-coverage problem, not a threshold-tuning problem.

2. **L2 → L6 is elastic to threshold loosening.** Lowering `unemployment_min` from 6.5 increases contraction onsets (11 → 31 at 30%), showing the L2 pathway is threshold-sensitive.

3. **L1 → L6 stays at 0 through 30% loosening** in this simulation because:
   - HY data still absent before 2023 (unchanged by threshold scaling).
   - At 30% looser, `hy_spread_min` for contraction becomes 4.2 — theoretically reachable (max 4.61) — but contraction also requires `nfci` conjunction and onset detection; the simulation still produced zero contraction onsets, indicating the NFCI + HY/YC conjunction and short HY history window prevent L1 contraction episodes even under loosened rules.

4. **Total episode ceiling at 30% looser (43)** is still far below the primary-edge gate of 50 train episodes, and **0 of those 43 would count toward the gated train metric** for L1 → L2.

---

## 5. Methodology

Analysis performed by replaying frozen `config.yaml` rules against `mve/data/mve.sqlite`:

- **Phase series:** Rebuilt L1/L2 daily phases using the same point-in-time observation lookup pattern as `mve/states.py` (latest observation with `release_date ≤ as_of`).
- **Onset detection:** Matches `mve/transitions.py` — count entries into `source_triggers` from non-trigger states.
- **Looser thresholds:**
  - L1 `nfci_min`, `hy_spread_min`: multiply by `(1 − pct)`
  - L1 `late_cycle` `yield_curve_max`: multiply by `(1 + pct)` (more permissive)
  - L1 `contraction` `yield_curve_max`: multiply by `(1 − pct)` (note: moves toward zero, not more negative — a conservative loosening bias for contraction via yield curve)
  - L2 `unemployment_min`: multiply by `(1 − pct)`
- **Input coverage:** Derived from `daily_states.inputs_json` for layer L1.
- **Cross-check:** Recomputed current-threshold episode counts match DB `transition_episodes` table (15 total).

---

## 6. Reality vs. Implementation — Final Determination

| Question | Answer |
|----------|--------|
| Is 15 episodes what the real economy "produces" in this window? | **No.** The 2008–2014 period had clear credit and macro stress; L2 detected it (10 train episodes). L1 did not because HY data is absent for the train window and rules refuse to fire without it. |
| Is 15 episodes what **these rules + this data + onset detection** produce? | **Yes.** Recomputation matches exactly. |
| Would a researcher conclude "credit does not lead macro" from this run? | **Not safely.** The primary edge was unobservable in train. Holdout shows 4/4 hits but N = 4. |
| What would change the conclusion without touching gates? | (Analysis only — not recommendations to implement) Full HY backfill, partial-input rule evaluation, contraction threshold aligned to observed HY range, and/or dwell-based or regime-duration episode definitions would materially change episode counts. |

### Bottom line

> **Low sample size is primarily a property of our implementation** (data coverage, all-input gate, unreachable contraction threshold, onset-only detection, and train/holdout alignment), **not** a validated property of macro reality. The L2 → L6 edge demonstrates that the pipeline *can* detect stress episodes when the source layer is observable in the train window. The L1 → L2 failure is an instrumentation gap, not evidence that credit–macro coupling is absent.

---

## Appendix A — Key Input Statistics (L1, days with non-null values)

| Series | Min | Median | Max | Notes |
|--------|-----|--------|-----|-------|
| NFCI | −0.794 | −0.501 | 3.066 | 376 days ≥ 0.5 |
| HY OAS | 2.59 | 3.13 | 4.61 | 0 days ≥ 6.0; series in DB from 2023-06-26 only |
| 10Y−2Y | −1.08 | 0.83 | 2.91 | 465 days ≤ −0.25 |

## Appendix B — Episode Detection Logic (frozen)

```
Episode onset: source_phase enters source_triggers from outside triggers
L1 → L2 triggers: late_cycle, contraction
L1 → L6 triggers: contraction only
L2 → L6 triggers: contraction
Primary gate: ≥ 50 train episodes for L1 → L2
```

## Appendix C — Related Artifacts

- `mve/MVE_REPORT.md` — pipeline verdict (`insufficient_power`)
- `mve/config.yaml` — frozen thresholds and transition definitions
- `mve/data/mve.sqlite` — `transition_episodes`, `daily_states`, `snapshots`, `observations`
