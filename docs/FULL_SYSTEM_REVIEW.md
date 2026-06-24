# Full System Review — UMSM (All Six Layers Active)

**Date:** Post Phase 2D Step I  
**Scope:** Architecture audit only — no feature work  
**Evidence:** `data/umsm.sqlite` (10,208 snapshots, build through 2026-06-24), codebase inspection, `mve/` frozen  
**Tone:** Critical assessment, not a success report

---

## Executive verdict

The platform now produces a complete daily **SystemSnapshot** with six active layers. That is a real milestone: ingest → layer states → snapshot → report works end-to-end.

It is **not** yet a validated unified system model. It is a **rule-labeled macro/sentiment/price dashboard** with a thin meta-layer (L5) on top. Most layers are MVE 1.3 rules or Stage-1 heuristics frozen without out-of-sample validation. The interaction graph is decorative. L5 coherence is low on average and is structurally sensitive to L3↔L6 opposition in long bull samples.

**Do not add features next.** Run validation, episode studies, and redundancy measurement before Phase 3 (forecasts/learning).

---

## 1. Current architecture

### 1.1 What exists today

```
ingest (FRED CSV + Yahoo)
    → observations (11 series, 1986+)
    → layer_states (6 layers × calendar dates)
    → system_snapshots (primary artifact)
    → report / health / status CLI
```

| Component | Status | Notes |
|-----------|--------|-------|
| **Observation engine** | Operational | Catalog-driven; FRED public CSV fallback; Yahoo for SPX only |
| **L1–L4, L6 estimators** | Active | L1/L2/L6 = MVE 1.3 verbatim; L3/L4 = Stage 1 rules |
| **L5 estimator** | Active | `v1-rules-l5-stage1`; reads upstream phases only |
| **Interaction graph** | Seed only | 3 edges, weights 0.0, `learning_enabled: false` |
| **Regime classifier** | Active | `classify_regime(L1, L2)` → 5 coarse codes |
| **Forecast composer** | **Not built** | Correct for current phase |
| **Recursive learning** | **Not built** | Correct for current phase |
| **dissent_map** | Populated | From L5 `dissent_pairs` |

### 1.2 Build order (important)

Per calendar date: **L1 → L2 → L3 → L4 → L6 → L5**. L5 receives same-day upstream states in memory. L5 does not query `layer_states` at build time (by design).

### 1.3 Calendar coupling

The trading calendar is **SPX dates ∪ credit_stress dates**. The system's time index is equity-market-centric even when L1/L2/L4 are monthly. That is an architectural choice inherited from MVE, not a neutral macro calendar.

### 1.4 Primary artifact alignment

`ARCHITECTURE.md` says SystemSnapshot is primary; the implementation matches that. `umsm report latest` and `snapshot build` are the right focal commands. No drift into `umsm forecast` yet.

---

## 2. Layer purpose fidelity

| Layer | Intended purpose | Current implementation | Verdict |
|-------|------------------|------------------------|---------|
| **L1** Money & Credit | Policy, credit cycle, liquidity | NFCI, HY spread (BAA10Y), yield curve, fed funds; 3-phase enum | **Partially faithful.** Captures financial conditions, not full credit cycle (no SLOOS, no balance sheet, no money supply in rules). |
| **L2** Macroeconomics | Growth, inflation, labor | UNRATE, CPI YoY, INDPRO momentum; 3-phase enum | **Partially faithful.** Thin vs LAYER_DEFINITIONS (no GDP, PMI, output gap). INDPRO does double duty with L4. |
| **L3** Psychology | Sentiment, positioning, risk appetite | UMCSENT primary; VIXCLS context-only | **Mostly faithful for Stage 1.** Survey-first is correct. No flows, COT, AAII yet. |
| **L4** Corporate / business health | Business activity, not valuation | INDPRO cross-read + TCU; Rule L4-A | **Faithful at aggregate activity level.** Not corporate fundamentals in the LAYER_DEFINITIONS sense (no earnings, margins, balance sheets). Name oversells scope. |
| **L5** Quantitative relationships | Cross-layer structure | Polarity maps, coherence, dissent, redundancy flags | **Faithful as meta-layer plumbing.** Not yet statistical relationships in the econometric sense. |
| **L6** Technical price behavior | Price structure symptom | 50/200 SMA rules on SPX | **Faithful but minimal.** Classic TA; appropriate as symptom layer only. |

### Per-layer concerns

**L1 rarely contracts.** Historical distribution: `expansion` 74.5%, `late_cycle` 25.1%, `contraction` 0.5% (47 days in 10,208). MVE thresholds may be too strict for NFCI/HY in the post-2009 sample, so L1 stays “optimistic” for long stretches.

**L2 is often `slowdown`.** 50.3% of days — partly because `cpi_yoy > 4` triggers slowdown regardless of unemployment trend. Inflation rule dominates in 2022–2024.

**L4 phase names imply corporate health** but inputs are two macro production series. The layer measures **industrial activity**, not corporate financial health.

**L6 is structurally bullish** in this backfill: `uptrend` 63.8% of days (1986–2026 SPX sample). Any meta-layer that maps L6 `uptrend` → +1 will bias long-horizon integration metrics.

---

## 3. Layer overlap

### 3.1 Documented / measured overlap

| Pair | Mechanism | Severity |
|------|-----------|----------|
| **L2 ↔ L4** | Shared `INDPRO` observations; different rules but same underlying series | **High** |
| **L3 ↔ L6** | Fear/greed vs price trend; feedback edge in seed graph | **High (conceptual)** |
| **L1 ↔ L2** | Regime classifier uses both; credit and growth entangled in reality | **Medium** |
| **L2 ↔ L6** | Growth slowdown vs price uptrend common in late cycle | **Medium** |

**L2/L4 directional agreement** (bull/bear heuristic, last 365d): **41.7%** — far from independent.

**L3/L6 dissent** (L5 flagging opposing polarity, last 365d): **90.1%** of days. This is not necessarily “wrong” (sentiment often lags price), but it means L5 will **frequently** report tension between psychology and price in bull markets with weak survey readings.

### 3.2 False diversity risk

Six layers do not mean six independent observatories. At least two pairs (L2–L4, L3–L6) are partially redundant or mechanically opposed. `MODEL_INTELLIGENCE_METRICS` A4 (layer independence) would likely fail if computed naïvely on encoded phases.

L5 **does** flag L2–L4 redundancy when polarities align — that is working as designed. It does not remove the redundancy from upstream layers.

---

## 4. Price contamination outside L6

### 4.1 Hard rule (catalog)

| Check | Result |
|-------|--------|
| `is_price_series = true` only on `spx_close` (L6) | **Pass** |
| L5 reads `observations` | **Pass** (no SQL) |
| L1–L4 estimators call `price_history` | **Pass** |

### 4.2 Soft contamination (market-derived, not OHLCV)

| Source | Layer | Issue |
|--------|-------|-------|
| **VIXCLS** | L3 context | Implied vol on equities — **price-derived**, ingested and stored. Not used for L3 phase (correct), but present in DB and reports. |
| **BAA10Y** (HY OAS proxy) | L1 | **Market-priced** credit spread, not “pure” macro accounting data. Appropriate for L1 but still market-observed. |
| **T10Y2Y, DFF** | L1 | Rate market / policy rate — standard for credit layer. |
| **SPX calendar** | Engine | Daily equity dates drive snapshot frequency for monthly macro layers. |

### 4.3 Indirect contamination via L5

L5 does not read prices, but it **reads L6 `market_structure`**, which is entirely SPX SMA-derived. Roughly one-fifth of L5’s polarity vote is price-encoded. Combined with L3–L6 redundancy registration, this is acknowledged but not neutralized.

### 4.4 Report leakage

`report latest` prints `L6: close=7365.46` under “Active layer inputs.” That is correct for L6 but reinforces price salience in the primary inspection path.

**Verdict:** No OHLCV rule violation. **Meaningful market-price adjacency** via VIX (context), credit spreads (L1), and L6 state feeding L5.

---

## 5. L5: meta-layer vs signal engine

### 5.1 What L5 does correctly

- Reads **only** upstream `phase`, `confidence`, `field` — Rule L5-A enforced in code
- Produces **diagnostic** outputs: `cross_layer_coherence`, `dissent_pairs`, `redundancy_flags`, `regime_consistency`
- Populates `dissent_map` — fills a gap that existed when L5 was stub
- Does **not** output trade direction, position size, or forecasts
- Does **not** learn or update interaction weights

### 5.2 Signal-engine risk (latent)

| Risk | Evidence |
|------|----------|
| `quantitative_phase` sounds actionable | `fragmented`, `aligned` invite “risk on/off” interpretation |
| Polarity maps are arbitrary | `slowdown` = 0, `fear` = -1, `uptrend` = +1 — not empirically validated |
| Low L5 confidence ignored | Latest conf **0.26** (staleness penalty) while phase still shown prominently |
| L6 overweight in tension | L3–L6 dissent on 90% of recent days — meta-layer becomes “sentiment vs price” monitor |

### 5.3 Historical L5 distribution (all snapshots)

| Phase | Share |
|-------|-------|
| `fragmented` | 34.8% |
| `redundant` | 32.8% |
| `mixed` | 27.7% |
| `aligned` | 3.5% |
| `transitioning` | 1.2% |

**Mean `cross_layer_coherence` (365d): 0.26.** The system is **rarely aligned** under current maps. That may be honest — or the maps/thresholds may be incoherent across qualitatively different phase enums.

**Verdict:** L5 is architecturally a meta-layer, not a trading engine. Operationally it behaves like a **coherence/dissent dashboard** whose labels should not drive decisions without validation.

---

## 6. Latest snapshot interpretation (2026-06-24)

| Layer | Phase | Reading |
|-------|-------|---------|
| L1 | `expansion` | Financial conditions not in late-cycle/contraction bucket (NFCI low, spreads moderate) |
| L2 | `slowdown` | Likely CPI YoY > 4% rule and/or macro softness signals — **not** full contraction |
| L3 | `fear` | UMCSENT 49.8 — weak consumer sentiment |
| L4 | `stable` | INDPRO YoY ~1.7%, TCU ~76% — mid activity, not boom/bust |
| L6 | `uptrend` | SPX above 200DMA with positive 50/200 alignment |
| L5 | `fragmented` | Coherence 0.33, tension 0.65 |

**Regime:** `growth_contraction` (0.55) — from L1 `expansion` + L2 `slowdown` only; ignores L3/L4/L6/L5.

**Dissent (2 pairs):**

- **L1–L3:** Credit/expansion polarity vs fear — plausible late-cycle unease
- **L3–L6:** Fear vs uptrend — classic “bad mood, good tape”

**Redundancy:** L2–L4 flagged (shared activity signal alignment on polarity map).

**Coherent story (not a forecast):** Financial conditions are loose enough to call expansion, but macro rules say slowdown, sentiment is poor, industrial activity is middling, and price trend is up. The system is **internally split** — not broken. L5’s `fragmented` label matches that.

**What this snapshot does not say:** Whether SPX falls, whether recession is imminent, or which layer is “right.”

---

## 7. Known weaknesses

### Platform / data

1. **Monthly macro layers on a daily equity calendar** — staleness flags are chronic (`stale` 45–84d behind snapshot for UMCSENT, INDPRO, etc.).
2. **No revision handling** — macro observations stored as ingested; FRED revisions not tracked.
3. **Single-region US-only** — all series US-centric.
4. **Interaction graph unused** — seed edges with zero weight; no dynamic validation.
5. **Regime ignores L3–L6** — `growth_contraction` can coexist with L5 `fragmented` and L6 `uptrend` without reconciliation.

### Estimators

6. **L1 contraction under-triggers** — may miss credit stress episodes that MVE 1.3 labeled differently in sparse HY history (see `EPISODE_ANALYSIS.md`).
7. **L2 slowdown inflation gate** — high CPI forces slowdown even when labor market tight.
8. **L4 naming vs content** — `corporate_health_phase` overstates what TCU+INDPRO measure.
9. **L3 Stage 1 only** — no positioning (COT), no AAII; UMCSENT alone is thin psychology.
10. **L6 single-instrument TA** — no breadth, no vol regime beyond price SMAs.

### L5

11. **Polarity reduction loses information** — five different enums collapsed to {-1,0,+1}.
12. **Confidence gating asymmetric** — L5 confidence penalized by upstream monthly staleness it does not control.
13. **`transitioning` rare (1.2%)** — co-flip rule may be too strict for daily vs monthly phase changes.
14. **`aligned` rare (3.5%)** — may indicate map/threshold problem, not market reality.

### Process

15. **No out-of-sample state validation** — rules frozen from MVE or pre-registered Stage plans without hit-rate reporting in UMSM.
16. **Phase 2 exit criteria from roadmap** not re-checked against this build.

---

## 8. Highest-risk assumptions

| # | Assumption | If wrong |
|---|------------|----------|
| A1 | **Phase enums are comparable across layers** via polarity maps | L5 coherence/dissent are meaningless aggregates |
| A2 | **INDPRO in L2 and L4 measures different subsystems** | False precision; redundancy inflates agreement |
| A3 | **UMCSENT is independent of SPX trend** at monthly frequency | L3–L6 dissent is structural artifact, not insight |
| A4 | **L6 uptrend = “bullish” for system integration** | Long-sample bull bias poisons L5 metrics |
| A5 | **MVE L1/L2/L6 rules transfer to 1986–2026 UMSM** without revalidation | Wrong credit/macro labels in pre-1990s HY gaps |
| A6 | **Regime = f(L1, L2) only** is sufficient | Regime mislabels periods where psychology/price dominate |
| A7 | **Rule thresholds are “frozen” therefore honest** | Frozen wrong rules are still wrong |
| A8 | **Six active layers ⇒ system model complete** | May be six labels on ~8 FRED series + SPX |
| A9 | **Low L5 coherence ⇒ high uncertainty** (vs broken maps) | Operators misread noise as signal |
| A10 | **Static seed graph can later be “learned”** without architecture change | Learning may retrofit scanner behavior onto SPX outcomes |

---

## 9. What should be validated next

**No new ingest. No new layers. No forecasts.** Validation only.

### 9.1 Priority 1 — Redundancy and independence (quantified)

- Compute pairwise phase agreement / Cohen’s kappa for L2–L4, L3–L6, L1–L2 on full history
- Compare **with** vs **without** INDPRO in L4 (counterfactual not implemented — document as study design)
- Target: document |ρ| or κ per pair; flag pairs > 0.85 per `MODEL_INTELLIGENCE_METRICS`

### 9.2 Priority 2 — Episode replay

Fixed dates (pre-registered in Phase 2D plan):

| Episode | Question |
|---------|----------|
| 2008-10 | Does L1 contract? L5 fragment? |
| 2020-03 | Transitioning flips? Dissent pattern? |
| 2022 (inflation) | L2 slowdown vs L6 range/downtrend? |
| 2026-06-24 (latest) | Manual narrative vs automated — already split |

Pass/fail: **qualitative plausibility**, not PnL.

### 9.3 Priority 3 — L1/L2 MVE fidelity

- Compare UMSM L1/L2 phases to frozen `mve/` outputs on overlapping dates (should be identical for ported logic)
- Any drift = build bug; identity = necessary but not sufficient for correctness

### 9.4 Priority 4 — L5 sensitivity

- Re-run L5 metrics with L6 **excluded** from polarity vote (counterfactual analysis in notebook/script — not production change yet)
- Report how much L3–L6 dissent drives `fragmented` share

### 9.5 Priority 5 — Staleness policy

- Decide whether monthly layers should **forward-fill state** on daily calendar with explicit `staleness_hours` only, or **subsample snapshots** to macro release dates
- Current daily snapshots with 54–84d stale macro are technically honest but operationally awkward

### 9.6 Priority 6 — Phase 3 gate criteria (define before building forecasts)

Suggested gates (from `PHASE_1_REVIEW`, adapted):

- [ ] Pairwise independence documented; no unexplained κ > 0.85
- [ ] Episode replay signed off for ≥4 stress periods
- [ ] L5 coherence distribution interpreted (not dismissed)
- [ ] Explicit decision on VIX: remain context-only or remove from ingest
- [ ] Regime classifier scope documented (L1+L2 only) or revised

---

## 10. Recommended next phase

### Name: **Phase 2E — System Validation (read-only)**

| In | Out |
|----|-----|
| Episode reports, κ/ρ matrix, MVE parity check, L5 sensitivity memo | New series, new layers, forecasts, learning, trading |
| `docs/PHASE_2E_VALIDATION_REPORT.md` | Code changes except bugfixes found during parity check |

### Do not start Phase 3 until

1. Redundancy is **measured**, not just flagged by L5 rules  
2. At least four stress episodes have documented layer behavior  
3. Team agrees whether `corporate_health_phase` should be renamed to `business_activity_phase` (doc-only)  
4. Phase 3 gate checklist is written and approved  

### Phase 3 (when gated): Forecast composer

Only after validation: state-transition forecasts, **not** SPX direction as primary target. Interaction graph remains hypothesis until system-loop scores exist.

### Explicitly defer

- AAII / COT / NFIB ingest  
- Interaction weight learning  
- `umsm forecast` on SPX  
- Scanner-style CLI defaults  
- Any recursive learner tied to price outcomes  

---

## Appendix A — Active estimator versions

| Layer | Version |
|-------|---------|
| L1 | `v1-rules-mve13` |
| L2 | `v1-rules-mve13` |
| L3 | `v1-rules-l3-stage1` |
| L4 | `v1-rules-l4-stage1` |
| L5 | `v1-rules-l5-stage1` |
| L6 | `v1-rules-mve13` |

## Appendix B — Ingest scope (11 series)

`nfci`, `credit_stress`, `yield_curve`, `fed_funds`, `cpi`, `unemployment`, `indprod`, `consumer_sentiment`, `vix_context`, `capacity_util`, `spx_close`

## Appendix C — `mve/` status

**Untouched** in Phase 2B–2D. UMSM L1/L2/L6 remain ports of MVE 1.3 rules. MVE remains frozen validation evidence, not the live platform.

---

## References

- `docs/ARCHITECTURE.md`
- `docs/LAYER_DEFINITIONS.md`
- `docs/PHASE_1_REVIEW.md`
- `docs/MODEL_INTELLIGENCE_METRICS.md`
- `docs/PHASE_2D_L5_QUANT_RELATIONSHIPS_PLAN.md`
- `docs/PHASE_2C_STATUS.md`, `docs/PHASE_2D_STATUS.md`
- `config/series_catalog.yaml`, `config/layers.yaml`
