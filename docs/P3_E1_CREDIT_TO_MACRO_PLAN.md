# P3-E1 Plan — Credit-to-Macro Skill (L1 → L2)

**Status:** Planning only — no implementation  
**Authority:** `docs/PHASE_3_FORECAST_SKILL_PLAN.md`, `docs/P3_E0_REPORT.md`, `docs/LAYER_DEFINITIONS.md`  
**Prerequisite:** P3-E0 complete (**NO SKILL DETECTED** for L6 transition via full snapshot)

---

## Executive summary

P3-E1 tests a **directed domain hypothesis** from architecture: money and credit conditions (L1) may **lead** macro growth phase (L2) with lag. This is narrower and more economically grounded than P3-E0, which tested whether the **full snapshot** predicts L6 technical flips.

> **Core question:** Do L1 credit conditions at time *t* improve prediction of future L2 macro deterioration beyond persistence and simple baselines?

**Preferred target:** L2 deterioration within **1–2 quarters**.  
**Excluded:** L6 targets, trading, P&L, layer rule changes, threshold tuning, `mve/` modifications.

**Deliverable after execution (not now):** `docs/P3_E1_REPORT.md` + `docs/validation_artifacts/p3/p3_e1_credit_to_macro.json`

---

## Relationship to P3-E0

| P3-E0 finding | P3-E1 implication |
|---------------|-------------------|
| Full snapshot did not beat L6-only (0/5 folds) | Do **not** repeat “all layers” design; test **L1 → L2** only |
| L6-only dominated | **No L6** in any model or target |
| Walk-forward framework worked | Reuse fold years, embargo logic, metrics stack |
| Valid negative results accepted | P3-E1 may also return NO SKILL — do not tune rules |

P3-E0 failure does **not** rule out L1→L2 lead-lag. Credit-cycle theory (LAYER_DEFINITIONS §L1) explicitly posits L1 leading L2; P3-E0 never tested that edge.

---

## Constraints (mandatory)

| Rule | Requirement |
|------|-------------|
| Data | `data/umsm.sqlite` snapshots / `layer_states` only |
| Layer logic | Frozen — no estimator or threshold changes |
| Tuning | No post-hoc threshold or model tuning to pass gates |
| Trading | None — no signals, positions, returns, Sharpe |
| Targets | L2 domain only — **no L6** |
| `mve/` | Read-only / untouched |
| OOS | Walk-forward out-of-sample only |

---

## 1. Forecast target

### 1.1 Primary target (gate): `L2_deterioration`

**Definition:** Binary event at horizon *H*:

```
ordinal(L2) = 0 if expansion, 1 if slowdown, 2 if contraction

L2_deterioration(t, H) = 1  if ordinal(L2_{t+H}) > ordinal(L2_t)
                         = 0  otherwise
```

**Interpretation:** Macro phase **worsens** by at least one step within *H* (expansion→slowdown/contraction, or slowdown→contraction). Improvements and unchanged phase → 0.

**Label source:** `layer_states` where `layer_code = 'L2'`, field `state_data.phase`.

### 1.2 Secondary target (exploratory, non-gating): `L2_enter_contraction`

```
L2_enter_contraction(t, H) = 1  if L2_{t+H} = contraction AND L2_t ≠ contraction
                              = 0  otherwise
```

Lower frequency, higher severity — report only; does not determine pass/fail.

### 1.3 Sampling cadence (pre-registered)

L2 is driven by **monthly** series (CPI, unemployment, INDPRO) forward-filled on the daily calendar. Using every trading day creates **overlapping, non-independent** rows with identical L2 phase for weeks.

**P3-E1 primary sample:** **Month-end trading dates only** — last available snapshot date in each calendar month where L2 state exists.

| Choice | Rationale |
|--------|-----------|
| Month-end subsample | Aligns one row ≈ one macro observation cadence; reduces pseudo-replication |
| Daily sensitivity (optional) | Run after primary gate; not used for verdict |

### 1.4 Eligibility

- Row at *t* must have valid L1 and L2 phase and confidence.
- Row at *t+H* must exist (same month-end series).
- Exclude rows where `as_of >= 2026-01-01` (consistent with P3-E0 manifest).

---

## 2. Horizon options

Macro deterioration “within 1–2 quarters” maps to **month-end hops**, not trading days:

| ID | Horizon | Definition on month-end series | Role |
|----|---------|----------------------------------|------|
| **H1** | **1 quarter** | Compare L2 phase at month *m* vs month *m+3* | **Primary gate horizon** |
| **H2** | **2 quarters** | Compare L2 phase at month *m* vs month *m+6* | Exploratory |
| ~~H3~~ | ~~63 trading days~~ | Rejected for primary — misaligned with L2 monthly physics | — |

**Embargo (month-end):** Train labels must not use L2 outcomes after train cutoff; gap of **H1 months (3)** between last train month and first test month.

---

## 3. Models and baselines

All models output P(`L2_deterioration` = 1). Frozen specification — **L2 logistic regression** (same `p3_common.py` stack as P3-E0), no hyperparameter search.

| ID | Model | Features | Role |
|----|-------|----------|------|
| **B0** | **Persistence** | P(deterioration) = 0 — predict no worsening | Minimum bar |
| **B1** | **Random / base rate** | P = mean(y) on train fold (constant) | Sanity check |
| **B2** | **L2-only** | L2 phase one-hot + L2 confidence + L2 ordinal + L2 changed in prior 3 months | **Key competitor** — current macro predicts future macro |
| **M1** | **L1-only** (test arm) | L1 phase one-hot + L1 confidence + L1 staleness (scaled) + binary `late_cycle` | **Primary test** — does credit lead macro? |

**Not in scope for P3-E1:** L3–L6, L5 meta, full snapshot, SPX-derived features.

### 3.1 Information-gain question

P3-E1 passes only if **M1 (L1-only)** beats **B2 (L2-only)** OOS — i.e., credit state contains incremental information about **future** L2 deterioration beyond **current** L2 state.

Beating B0 (persistence) alone is **insufficient** (same lesson as P3-E0 vs random).

---

## 4. Walk-forward design

Reuse P3-E0 fold calendar adapted to month-end rows:

| Parameter | Value |
|-----------|-------|
| Folds | 5 |
| Test years | 1996, 2001, 2006, 2011, 2016 |
| Train | Expanding — all month-ends from start through train cutoff |
| Test | All month-ends in test calendar year |
| Min train | ≥5 years of month-ends (~60 rows minimum) |
| Embargo | 3 month-ends (H1) before first test month |
| Data start | First month-end with L1+L2 present (~1986) |
| Data end | 2025-12 (exclusive of 2026) |

### 4.1 Fold example (H1 = 3 months)

| Fold | Test year | Train through | Test months |
|------|-----------|---------------|-------------|
| 1 | 1996 | 1995-09 (embargo) | 1996-01 … 1996-12 |
| 2 | 2001 | 2000-09 | 2001-01 … 2001-12 |
| … | … | … | … |

Exact cutoffs computed from month-end index in implementation manifest.

---

## 5. Metrics

| Metric | Use |
|--------|-----|
| **Brier score** | Primary discrimination metric (lower better) |
| **Calibration error** | Decile \|actual − midpoint\| (MODEL_INTELLIGENCE B2) |
| **Event rate** | Report per fold — deterioration base rate |
| **ΔBrier** | Brier(baseline) − Brier(model) — positive favors model |
| **Accuracy** | Report only — not sufficient for gate |

**No P&L, no returns, no hit-rate on trades.**

### 5.1 Optional diagnostics (non-gating)

| Diagnostic | Purpose |
|------------|---------|
| Stratified event rate by L1 phase | Describe where signal might live (`late_cycle`, `contraction`) |
| Lead-lag table | P(deterioration \| L1 phase at t) by horizon |
| L1=`late_cycle` subsample | Credit-cycle narrative test |

---

## 6. Pass/fail gates

### 6.1 Primary gates (H1, month-end, M1 vs baselines)

| Gate | Pass | Fail |
|------|------|------|
| **E1-S1** | M1 beats B0 (persistence) on Brier in **≥3/5** folds | <3/5 |
| **E1-S2** | M1 beats B2 (L2-only) on Brier in **≥3/5** folds | <3/5 |
| **E1-S3** | M1 mean OOS Brier < B2 mean OOS Brier | M1 ≥ B2 |
| **E1-S4** | No lookahead — labels use only L2 at t+H; features use only L1/L2 at t | Any violation |

### 6.2 Overall verdict

| Verdict | Conditions |
|---------|------------|
| **SKILL CONFIRMED** | E1-S1 AND E1-S2 AND E1-S4 |
| **NO SKILL DETECTED** | E1-S2 Fail OR E1-S1 Fail |
| **INCONCLUSIVE** | E1-S2 Pass in exactly 2/5 folds — document; do not tune |

**SKILL CONFIRMED** means: *L1 credit conditions add OOS information about L2 deterioration beyond current L2 state.* It does **not** authorize trading or layer changes.

### 6.3 Secondary horizon (H2)

Report Brier for H2=6 months. **Does not change verdict.** If H1 fails and H2 passes, note as exploratory lead-lag hint only.

---

## 7. Risks

| Risk | Description | Mitigation |
|------|-------------|------------|
| **Monthly forward-fill** | L2 phase may be unchanged for weeks until release; daily rows duplicate signal | **Month-end subsample** (primary) |
| **L1–L2 entanglement** | L2-only is a strong baseline; κ(L1,L2) modest but economics coupled | Pre-register M1 vs B2; accept honest null |
| **Low event rate** | Long expansion regimes → few deterioration events | Report per-fold event rate; avoid tuning thresholds |
| **Crisis feedback L6→L1** | In crises L1 may lag price (LAYER_DEFINITIONS) | P3-E1 excludes L6; document episode sensitivity post-hoc |
| **Sparse L1 `contraction`** | Rare phase (~0.5% daily in 2E) | Collapse or bucket rare phases in manifest; no rule change |
| **Non-independence** | Adjacent month-ends share overlapping macro window | Month-end reduces; acknowledge in report |
| **Data revisions** | FRED revises CPI/INDPRO | Same vintage policy as P3-E0; document |
| **Trading creep** | “Deterioration” sounds tradeable | Brier/calibration only; no returns |
| **P3-E0 discouragement** | Prior null may bias interpretation | Separate hypothesis; L1→L2 is architecture-native |
| **Overfitting M1** | Few features but rare events | Walk-forward; fixed L2 penalty (e.g., 0.5); no HPO |

---

## 8. Smallest implementation plan

| Step | Task | Output | Changes |
|------|------|--------|---------|
| **E1-0** | Approve this plan | Signed plan | None |
| **E1-1** | Freeze manifest | `docs/phase3_manifests/p3_e1.json` | None |
| **E1-2** | Month-end row builder + label logic | `scripts/skill/p3_e1_credit_to_macro.py` | None |
| **E1-3** | Reuse `p3_common.py` metrics + logistic | shared module | None |
| **E1-4** | Runner | `scripts/skill/run_p3_e1.py` | None |
| **E1-5** | Execute walk-forward | `docs/validation_artifacts/p3/p3_e1_credit_to_macro.json` | None |
| **E1-6** | Report + verdict | `docs/P3_E1_REPORT.md` | None |

**Estimated scope:** ~1 module + manifest + runner; smaller than P3-E0 (fewer features, month-end rows only).

### 8.1 Manifest freeze (preview)

```json
{
  "experiment_id": "P3-E1",
  "target": "L2_deterioration",
  "horizon_primary_months": 3,
  "horizon_secondary_months": 6,
  "sample": "month_end",
  "test_years": [1996, 2001, 2006, 2011, 2016],
  "models": ["persistence", "base_rate", "l2_only", "l1_only"],
  "gate": { "beats_persistence_min_folds": 3, "beats_l2_only_min_folds": 3 }
}
```

---

## 9. Recommendation: implement P3-E1?

### Recommendation: **Yes — implement P3-E1**

| Factor | Assessment |
|--------|------------|
| **Hypothesis fit** | Architecture claims L1→L2 lead-lag; never tested in P3-E0 |
| **Domain purity** | No L6; macro-on-macro — aligned with MODEL_INTELLIGENCE domain forecasts |
| **Cost** | Low — reuses P3-E0 infrastructure; single new script + manifest |
| **P3-E0 result** | Negative for *omnibus* snapshot→L6; does not test credit→macro |
| **Downside** | Another honest null is valuable; blocks unjustified L1→L2 narrative in Phase 3+ |
| **Upside** | If SKILL CONFIRMED, justifies L1 as forward indicator in forecast composer planning (still no trading) |

### Conditions on implementation

1. **Use month-end subsample** — do not copy P3-E0 daily cadence for L2 targets.  
2. **Gate on M1 vs L2-only**, not vs full snapshot.  
3. **Do not tune** L1/L2 rules if NO SKILL — document and stop.  
4. **Defer P3-E2** (drawdown/stress) until P3-E1 verdict is recorded.

### When **not** to implement

- If project priority is strictly composer build regardless of skill evidence — **not recommended** per PHASE_3_FORECAST_SKILL_PLAN.  
- If month-end row count `< 60` train rows in early folds — verify in E1-2 before scoring; abort with INCONCLUSIVE if insufficient.

---

## 10. Success and failure interpretations

| Outcome | Interpretation | Next step |
|---------|----------------|-----------|
| **SKILL CONFIRMED** | L1 states contain OOS information about L2 deterioration | Plan P3-E3 or composer **diagnostic** input weighting doc — still no trading |
| **NO SKILL DETECTED** | Credit phase at t does not beat current macro for L2 deterioration | Document; do not market L1 as macro leading indicator; consider P3-E2 stress targets |
| **INCONCLUSIVE** | 2/5 folds only | Widen to H2 report or accept null; no tuning |

---

## References

- `docs/PHASE_3_FORECAST_SKILL_PLAN.md`
- `docs/P3_E0_REPORT.md`
- `docs/PHASE_2E_E2_CRISIS_REPORT.md` — L1 contraction sparsity
- `docs/LAYER_DEFINITIONS.md` — L1→L2 relationship
- `config/layers.yaml` — L1/L2 phase enums
- `data/umsm.sqlite` — sole data source
