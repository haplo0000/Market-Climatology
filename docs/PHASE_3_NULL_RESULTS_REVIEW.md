# Phase 3 Null Results Review — P3-E0 & P3-E1

**Status:** Review only — no code, no remediation, no tuning  
**Inputs:** `docs/P3_E0_REPORT.md`, `docs/P3_E1_REPORT.md`, Phase 2E validation artifacts  
**Method:** Interpret two consecutive **NO SKILL DETECTED** outcomes under pre-registered gates

---

## Executive summary

| Experiment | Question tested | Verdict | Decisive failure |
|------------|-----------------|---------|------------------|
| **P3-E0** | Does full snapshot predict L6 phase flips (21d)? | NO SKILL | 0/5 folds beat **L6-only** |
| **P3-E1** | Does L1 predict L2 deterioration (3m)? | NO SKILL | 0/5 folds beat **L2-only** |

Both experiments show **within-layer persistence and momentum carry signal**; **cross-layer incremental skill does not**. That pattern is consistent across price (L6) and macro (L2) targets.

**Phase 3 recommendation:** **Pivot** — continue skill measurement only on a **narrow, pre-registered** menu; **pause** forecast composer and cross-layer forecast narratives until a positive skill test exists.

---

## Results at a glance

### P3-E0 (L6 transition, H=21 trading days, daily)

| Model | Mean OOS Brier |
|-------|----------------|
| Persistence | 0.196 |
| Full snapshot | 0.158 |
| **L6-only** | **0.144** |

Full snapshot beats persistence 3/5 folds; beats L6-only **0/5**.

### P3-E1 (L2 deterioration, H=3 months, month-end)

| Model | Mean OOS Brier |
|-------|----------------|
| Persistence | 0.183 |
| L1-only | 0.150 |
| **L2-only** | **0.106** |

L1-only beats persistence 4/5 folds; beats L2-only **0/5**.

### Shared pattern

```
Cross-layer predictor  <  Target-layer-only baseline  (every fold, both experiments)
```

Phase 2E already established that layers are **narratively plausible** (G3 PASS) and **not redundant on κ** (G1/G2 PASS). Phase 3 adds: **plausible ≠ predictive** for cross-layer state transitions under current encodings.

---

## Question 1: Did the experiments fail because the architecture lacks skill?

### Answer: **Partially — but not uniformly.**

| Claim | Supported? | Evidence |
|-------|------------|----------|
| UMSM has **no** predictive content | **No** | L6-only and L2-only beat persistence; target-layer states carry OOS signal |
| UMSM has **no cross-layer** predictive content (as tested) | **Yes** | Full snapshot vs L6-only (0/5); L1-only vs L2-only (0/5) |
| The **six-layer integration** hypothesis is validated for forecasting | **No** | Omnibus snapshot and directed L1→L2 both failed incremental gates |

The architecture succeeds as a **descriptive system model** (2E episodes, coherence, dissent). It has not demonstrated **forward-looking integration skill** — the ability of layer A's state to improve prediction of layer B's future beyond B's own current state.

That is a failure of the **forecasting integration** claim, not necessarily of individual observatories. L6 encodes price structure; L2 encodes macro rules — each predicts its own near-term changes better than outsiders do.

---

## Question 2: Did they fail because the targets were poorly chosen?

### Answer: **Partly — targets were fair but narrow.**

| Target | Assessment |
|--------|------------|
| **P3-E0: L6 phase flip (21d)** | Reasonable first test — domain-native, daily cadence matches L6. **Limitation:** phase *transition* is a harsh binary; much L6 signal may live in *duration* and trend strength, not flip probability. Full snapshot might help **conditional** flip risk (e.g., L3 fear + L6 uptrend) but the test used a pooled logistic, not dissent-conditioned strata (2E E8 narrative). |
| **P3-E1: L2 ordinal deterioration (3m)** | Well-aligned with monthly macro physics and month-end sampling. **Limitation:** deterioration is symmetric to "any change"; L1 may lead **contraction** specifically, not generic slowdown. L1 `contraction` is almost absent (n=2). Target aggregates events L1 is structurally unable to separate. |

**Verdict:** Targets were **not obviously wrong** — they were pre-registered, domain-appropriate, and beatable by layer-native baselines (proving signal exists). They were **optimistic** for cross-layer skill: both tests asked whether *other* layers beat the *target layer's own state*, which is a high bar.

Poor target choice alone does not explain 0/5 vs layer-native baseline in **both** experiments. A single bad target might fail; two independent failures on different layers suggest a **systematic** issue (coarse states, strong baselines, or genuinely weak cross-layer lead-lag at these horizons).

---

## Question 3: Are the baselines too strong?

### Answer: **Yes — and by design.**

The pre-registered gates intentionally set a **hard incremental bar**:

| Baseline | Why it is strong |
|----------|------------------|
| **L6-only (P3-E0)** | L6 flip prediction uses L6 phase, confidence, and 10-day flip history — momentum/autocorrelation in the target series |
| **L2-only (P3-E1)** | L2 deterioration uses L2 phase, confidence, ordinal, and 3-month change flag — macro state is sticky but not static |
| **Persistence (both)** | Weak when event rate ≈ 20%; beating it is **necessary but not sufficient** |

Layer-native baselines are **correct** competitors. Weaker baselines (random only, persistence only) would have produced misleading "skill" claims:

- P3-E0 full snapshot beats persistence 3/5 — would tempt false positive if L6-only were omitted  
- P3-E1 L1-only beats persistence 4/5 — same trap  

**Conclusion:** Baselines are strong **appropriately**. The experiments failed the **right** test. Relaxing baselines to pass would violate Phase 3 discipline (MODEL_INTELLIGENCE §2.3: must beat persistence, not just random).

---

## Question 4: Are the layer states too coarse?

### Answer: **Yes — likely a major contributor.**

| Coarseness | Effect on tests |
|------------|-----------------|
| **3–5 phases per layer** | Collapses continuous macro/credit/psychology into bins; L1 `late_cycle` vs `expansion` shows similar deterioration rates (18% vs 21%) |
| **Monthly forward-fill on daily calendar (L2)** | P3-E1 mitigated via month-end; P3-E0 used daily rows where L2/L4/L3 are stale for weeks |
| **L1 `contraction` rarity** | 2 month-end rows — L1 lead-lag into contraction untestable |
| **Rule-based discrete phases** | No graded stress intensity; NFCI/HY signal variance inside `late_cycle` is discarded |
| **Confidence not used in gates** | Available but may not compensate for bin loss |

Coarse states are **consistent with Phase 2 design** (MVE port, rule layers, Stage 1 estimators). They are adequate for **snapshot narrative and episode plausibility** (2E G3). They may be **inadequate for marginal forecasting** where the information margin lives inside phases (spread levels, momentum of inputs, dissent patterns).

**Important distinction:** Coarseness explains why tests might **miss weak signal**; it does not justify tuning rules to pass. Finer states require a **versioned, gated** estimator change — not remediation of null results.

---

## Question 5: What hypotheses remain worth testing?

Hypotheses that are **still live**, **not contradicted**, and **pre-registered in spirit** (measure only, no tuning):

| ID | Hypothesis | Rationale | Priority |
|----|------------|-----------|----------|
| **H-A** | **Stress outcomes** (drawdown, vol regime, NFCI/credit spike) predicted by L1/L3 **better than SPX persistence** | P3-E0/E1 tested *layer phase transitions*, not market stress. Different outcome class. Planned as P3-E2. |
| **H-B** | **Dissent-conditioned** events — e.g., L3–L6 dissent → forward L6 flip | 2E shows 90% W365 dissent; P3-E0 pooled all days. Stratify by `dissent_map` content. |
| **H-C** | **L3 → L3/L6** sentiment mean-reversion (domain-native psychology) | Not tested; avoids omnibus snapshot. |
| **H-D** | **Regime transitions** (L1+L2 classifier output) | Lower frequency; longer horizons (6–12m). |
| **H-E** | **L2 → L4** activity deterioration (shared INDPRO channel, different target) | 2E documented L2–L4 overlap; directed test unlike L1→L2. |
| **H-F** | **Event-time / episode panels** — conditioning on 2E crisis windows only | Pooled OOS may dilute crisis-period lead-lag that exists episodically. |

**Not worth testing without new design:**

| ID | Hypothesis | Why defer |
|----|------------|-----------|
| P3-E1 at H=12m | Longer L1 lead | H=6m already failed vs L2-only |
| Full snapshot → anything | Omnibus integration | 0/5 vs L6-only; no evidence of integration skill |
| L5 phase → forward outcomes | L5 is meta; G4 low alignment | Use dissent/coherence as features in H-B, not L5 phase alone |
| SPX direction | Explicitly out of scope | PHASE_1_REVIEW / PHASE_3 plan |

---

## Question 6: What hypotheses should be retired?

Retire means **stop treating as working assumptions** in docs, composer planning, and narrative — not delete layers.

| Hypothesis | Status | Evidence |
|------------|--------|----------|
| **Full snapshot beats target-layer-only for near-term transitions** | **Retired** | P3-E0: 0/5 vs L6-only |
| **L1 credit phase leads L2 macro deterioration (3–6m)** | **Retired** | P3-E1: 0/5 vs L2-only; `late_cycle` ≈ `expansion` deterioration rate |
| **L5 coherence / fragmentation predicts L6 flips** | **Retired** (as standalone signal) | P3-E0 full snapshot (includes L5) failed; 2E G4 low alignment |
| **Non-price layers add OOS marginal skill generically** | **Retired** (generic form) | Both experiments: cross-layer < layer-native |
| **Phase 3 opens forecast composer on transition targets** | **Retired until positive skill** | Two nulls on primary hypotheses |
| **`late_cycle` is a strong forward macro risk flag** | **Retired** (in aggregate) | P3-E1 diagnostics: 18.2% vs 20.6% deterioration |

**Do not retire:**

| Item | Why keep |
|------|----------|
| **SystemSnapshot as primary artifact** | 2E narrative/episodes pass; descriptive value proven |
| **Layer independence / overlap docs** | G1/G2 measured; still true descriptively |
| **L6-only / L2-only as self-predictors** | Empirically supported — states have short-horizon autocorrelation |
| **Skill testing program** | Null results are success of measurement discipline |

---

## Question 7: Should Phase 3 continue, pause, or pivot?

### Recommendation: **Pivot**

| Option | When | Fit now |
|--------|------|---------|
| **Continue** (broad Phase 3) | Composer, learning, more transition targets | **Poor** — no skill evidence; risks trading creep |
| **Pause** (stop all Phase 3) | No hypotheses left | **Too harsh** — stress/dissent hypotheses untested |
| **Pivot** | Narrow skill program; freeze composer | **Best** |

### Pivot means

**Continue (narrow):**

1. **One** further pre-registered experiment maximum before reassessment — **P3-E2** (stress/drawdown or vol regime from L1/L3, **not** L6 direction as gate) **or** dissent-stratified post-hoc on existing P3-E0 artifacts (analysis-only, no new layer logic).
2. Keep walk-forward / Brier / layer-native baseline discipline.
3. Keep `umsm snapshot` as default product surface.

**Pause (explicit):**

1. **Forecast composer** implementation and `umsm forecast` CLI as primary deliverable.
2. **Interaction weight learning** and recursive learner tied to outcomes.
3. **Cross-layer transition forecasts** in product narrative (L1 leads L2, snapshot predicts L6 flips).
4. **Rule/threshold changes** motivated by null results.

**Do not pause:**

1. Snapshot building, ingest, reporting, episode diagnostics (2E CONDITIONAL ACCEPT scope).
2. Documentation of null results (this review).
3. Administrative G5 closure (MVE date gap) — orthogonal to skill.

### Decision matrix

| If next test… | Then… |
|---------------|-------|
| **P3-E2+ also null** | **Pause** skill program; architecture remains descriptive-only until Stage 2 data or versioned estimators |
| **One directed test passes** | **Continue** Phase 3 on **that target only** — composer planning scoped to proven edge |
| **Team wants composer anyway** | Reclassify as **engineering preview**, not validated skill — violates Phase 3 plan |

---

## Synthesis

The two null results are **informative, not empty**:

1. **Layer-native baselines are the right hurdle** — both experiments proved target layers carry short-horizon signal.  
2. **Cross-layer integration has not been demonstrated** for transition-type targets at tested horizons.  
3. **Coarse rule-based phases** may cap forecastable information without invalidating snapshot use for risk **description**.  
4. **2E plausibility and 3 skill are different gates** — passing one does not imply the other.

The honest read: UMSM v1 (Stage 1 rule layers, discrete phases) is a **validated state documentation system** with **unproven forward integration**. That is a **pivot signal**, not a project failure — provided the team does not reinterpret nulls as "needs tuning" or proceed to composer regardless.

---

## References

- `docs/P3_E0_REPORT.md`
- `docs/P3_E1_REPORT.md`
- `docs/PHASE_3_FORECAST_SKILL_PLAN.md`
- `docs/PHASE_2E_FINAL_ADJUDICATION.md`
- `docs/PHASE_2E_E2_OVERLAP_REPORT.md`
- `docs/LAYER_DEFINITIONS.md` — L1→L2 lead-lag (theory vs P3-E1)
- `docs/MODEL_INTELLIGENCE_METRICS.md` — baseline discipline
