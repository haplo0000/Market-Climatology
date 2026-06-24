# Phase 1 Review Report — UMSM V1

**Reviewer role:** Systems architect / market researcher (critical audit)  
**Date:** 2026-06-23  
**Revision:** P0 applied 2026-06-23  
**Scope:** All Phase 1 documents. No code reviewed.

---

## P0 Revision Status

| ID | Revision | Status |
|----|----------|--------|
| P0-4 | Five regimes standardized (incl. `dislocation`) | ✅ Applied |
| P0-3 | Price L6-only T0; L5 Phase 2 stub | ✅ Applied |
| P0-1 | SystemSnapshot primary artifact; daily materialized | ✅ Applied |
| P0-2 | Dual learning loops; state-transition metric | ✅ Applied |

**Decisions locked:** 5 regimes; L5 stub; state-transition primary; daily `system_snapshots`.

---

## Phase 1 Exit (Updated)

| Criterion | Status |
|-----------|--------|
| Eight documents exist | ✅ |
| P0 revisions applied | ✅ |
| Internally consistent (post-P0) | ✅ (residual risks documented below) |
| Phase 2 scope defined | ✅ |

**Verdict:** Phase 1 is **ready for Phase 2** implementation planning. Code should not begin until Phase 2 entry checklist is explicitly accepted.

---

## Original Review (2026-06-23) — Historical Context

The sections below document the pre-revision audit. Items marked ✅ in P0 table above address the headline failures. Residual risks remain in the final section.

**Original verdict:** Architecture directionally aligned but implementation path defaulted to scanner. **Post-P0:** path corrected in documentation; execution risk remains if Phase 2 deviates from revised DATA_SOURCES rules.

---

## 1. Architecture Summary

UMSM is specified as a six-layer research platform:

```
External data → Observation Engine → Layer State Estimators (L1–L6)
    → Interaction Graph → Forecast Composer → Outcome Tracker
    → Post-Mortem → Recursive Learner → (weight/calibration adjustments)
```

**Primary artifact (stated):** time-indexed **system state** + **interaction graph**, not trade signals.

**Six layers:** Money & Credit, Macroeconomics, Psychology, Companies, Quantitative Relationships, Technical Price Behavior — each mapped to an academic/practitioner discipline.

**Core mechanisms:**
- Layers emit structured state (and later forecasts) with confidence and provenance
- Interaction graph stores weighted edges between layers (causal, feedback, correlational)
- Forecast composer synthesizes layer outputs with dissent tracking
- Scoring compares predictions to outcomes per layer, per edge, and composite
- Recursive learner adjusts edge weights, regime weights, and calibration; structural changes require human approval

**Phased delivery:** Phase 1 docs → Phase 2 ingestion → Phase 3 state → Phase 4 forecast/score → Phase 5 learn → Phase 6 edge validation.

**Technology (proposed):** Python, PostgreSQL + TimescaleDB, rule-based estimators first, CLI + Jupyter.

**What is explicitly out of scope:** execution, scanners, signal streaming, position sizing, TradingView automation.

---

## 2. Facts / Hypotheses / Assumptions

### Facts (documented design decisions, internally specified)

| Item | Source |
|------|--------|
| Six layers with defined scopes, inputs, and state schemas | LAYER_DEFINITIONS |
| Observation → state → forecast → outcome → score → learn pipeline | ARCHITECTURE |
| Interaction graph is a persisted first-class entity | ARCHITECTURE, DATABASE_SCHEMA |
| Phase 2–4 planned data: FRED + Yahoo Finance (+ FMP, COT, AAII) | DATA_SOURCES, RESEARCH_ROADMAP |
| L6 regime weight cap = 0.25 | RECURSIVE_LEARNING, DATABASE_SCHEMA |
| Forecast horizons: 1W, 1M, 3M | RESEARCH_ROADMAP |
| Primary composite target: SPX | RESEARCH_ROADMAP |
| Human approval required for structural/hypothesis changes | RECURSIVE_LEARNING |
| Layer state estimation is independent in Phase 3 (own observations only) | LAYER_DEFINITIONS |
| Forecasts are immutable; outcomes and scores are appended | DATABASE_SCHEMA |

### Hypotheses (explicitly testable, may be wrong)

| Hypothesis | Where stated | Test method (specified) |
|------------|--------------|-------------------------|
| Linear cascade L1→L2→…→L6 is approximate structure | README, ARCHITECTURE | Hypothesis A/B (`H-linear` vs alternatives) |
| Cross-layer interactions can be parameterized as weighted edges | ARCHITECTURE | Interaction scoring + weight learning |
| Layer importance is regime-conditional | ARCHITECTURE, RECURSIVE_LEARNING | Regime × layer score matrix |
| Layers provide non-redundant information | RESEARCH_ROADMAP kill criteria | Inter-layer correlation < 0.9 |
| Unified composite beats any single layer | RESEARCH_ROADMAP success #6 | Baseline comparison |
| Dissent predicts forecast error | SCORING_FRAMEWORK | High-dissent vs low-dissent accuracy |
| Recursive learning improves calibration over time | RESEARCH_ROADMAP edge criteria | Trend in Brier score across learning cycles |
| Specific interaction strengths in seed matrix | LAYER_DEFINITIONS | Edge weight divergence from seed |

### Assumptions (implicit, often unstated or unvalidated)

| Assumption | Risk |
|------------|------|
| Six layers are the right granularity | May be arbitrary partition of a continuum |
| Rule-based thresholds can approximate subsystem state | May encode researcher priors, not system dynamics |
| JSONB homogenization preserves discipline-specific meaning | States become comparable but shallow |
| 200 forecast cycles yields statistical power | Likely insufficient for 5 regimes × 6 layers × 3 horizons |
| US-centric data generalizes to "the market" | Model is an SPX/US macro framework, not global |
| Post-mortem can identify "best/worst layer" | Attribution is ill-posed when layers correlate |
| Edge weight learning from correlational outcomes estimates causation | Conflation of correlation and mechanism |
| Free data stack is sufficient for layer independence | Same sources (FRED, Yahoo) thread through multiple layers |
| Researchers will use human approval gates | Process assumption, not enforced by architecture |
| "System model" can be separated from "price forecast" while composite target is SPX | Incentives pull toward price accuracy |

---

## 3. Unsupported Claims

Claims stated without derivation, evidence, or implementation path sufficient to trust them.

### 3.1 Quantitative thresholds

| Claim | Location | Problem |
|-------|----------|---------|
| Directional accuracy > 55% = edge | RESEARCH_ROADMAP, SCORING_FRAMEWORK | No power analysis; 55% over 200 trials is weak evidence; multiple-testing across horizons/regimes |
| Brier score < 0.24 | RESEARCH_ROADMAP | No baseline Brier computed for SPX 1M moves; threshold appears arbitrary |
| Sharpe of forecast returns > 0.5 | SCORING_FRAMEWORK | Strategy-like metric; undefined return construction; contradicts non-trading framing |
| MIN_EVIDENCE = 10 post-mortems per edge | RECURSIVE_LEARNING | Far too low for ~30 possible edges; guarantees noise fitting |
| Learning improves by cycle 100–200 | RECURSIVE_LEARNING maturity model | No theoretical or empirical basis in docs |
| Attribution quality correlates with forecast improvement | README | Aspirational; no mechanism specified |

### 3.2 Methodological claims

| Claim | Problem |
|-------|---------|
| Interaction score: `predicted_effect = source_layer_forecast × edge_weight` | Layer forecasts are heterogeneous (policy stance vs VIX vs EPS); multiplication is not defined across types |
| `realized_effect = actual change in target_layer_state` | Layer states are enums and floats on different scales; "change" is unspecified |
| Shapley attribution in Phase 4+ | Critical for attribution; deferred while attribution is priority #2 |
| Granger tests for sentiment lead/lag | Listed in failure modes; not in roadmap deliverables |
| Walk-forward validation prevents overfitting | 70/30 split on <100 samples is still fragile |
| "Total cost Phase 2–4: $0" | Ignores AAII scraping cost, FMP rate limits, Yahoo ToS risk, engineering time |

### 3.3 Conceptual claims

| Claim | Problem |
|-------|---------|
| "Price is not the focus" | Composite forecast primary target is SPX; L6 and L5 are price-saturated; success metrics are price-directional |
| "Not a scanner" | Phase 2 minimum stack is macro + price; L6 state includes support/resistance, momentum, breadth — scanner vocabulary |
| "Disciplines are partial observatories on the same system" | Docs don't demonstrate observational independence; shared FRED/Yahoo inputs create synthetic layers |
| "Recursive intelligence" | Phase 5 starts after Phase 4 already generates post-mortems; learning is weight-tuning, not structural understanding |
| decay_factor = 0.995 | Listed in RECURSIVE_LEARNING parameters but **not used** in the update formula |

### 3.4 Data availability claims

| Claim | Problem |
|-------|---------|
| FRED hosts Fama-French factors "if available" | Uncertain; French library is separate download |
| AAII sentiment "free" | Requires scraping; ToS may prohibit; not same reliability as API |
| FRED advance-decline line "if available" | May not exist as stated; breadth may require computation from constituents |
| L2 scoring on "GDP nowcast" in Phase 4 | Nowcast sources are T2 (Phase 3–4 enhancement), not T0 |

---

## 4. Contradictions Between Documents

### 4.1 Regime count

| Document | Statement |
|----------|-----------|
| ARCHITECTURE §5 | "four coarse regimes" |
| ARCHITECTURE table | **Five** regimes listed (includes `dislocation`) |
| RESEARCH_ROADMAP edge criteria | "Positive edge in ≥ **3 of 4** regimes" |
| SCORING_FRAMEWORK matrix | **Five** regime columns |

**Impact:** Edge criteria cannot be applied as written.

### 4.2 Layer independence vs cross-layer inputs

| Document | Statement |
|----------|-----------|
| LAYER_DEFINITIONS | State estimation: "each layer estimates state from its own observations only" |
| ARCHITECTURE LayerInput | Includes `upstream_states` in layer module input |
| LAYER_DEFINITIONS | "Layers must never directly write to another layer's state" |
| ARCHITECTURE diagram | Recursive Learner → all layer modules (implies layer modification) |
| RECURSIVE_LEARNING | Layer logic changes require human implementation; learner does not modify estimators |

**Impact:** Unclear whether layers are isolated observatories or coupled estimators. Diagram overstates learner scope.

### 4.3 Post-mortem ownership

| Phase | Deliverable |
|-------|-------------|
| Phase 4 exit criteria | "Post-mortem reports generated automatically" |
| Phase 5.1 | "Post-mortem engine (automated decomposition)" as **new** deliverable |

**Impact:** Phase boundaries blur; recursive loop falsely appears to start at Phase 5 when scoring/post-mortem already exist in Phase 4.

### 4.4 Optimization priorities

| Document | Priority order |
|----------|----------------|
| ARCHITECTURE | Accuracy is **deliberately last** (5th) |
| SCORING_FRAMEWORK layer weights | Directional = 0.35, "**most important for downstream use**" |
| RESEARCH_ROADMAP Phase 4 validation | Compare composite vs **buy-and-hold** |

**Impact:** Rhetoric says system-first; metrics say price-direction-first.

### 4.5 Price-is-symptom vs price-in-every-layer

| Principle | Violation |
|-----------|-----------|
| L6 is symptom layer; cap 25% | L5 inputs are entirely price/correlation; no cap on L5 |
| L4 is fundamentals | T0 includes "earnings yield from price/EPS" |
| L3 is psychology | T0 is VIX (implied vol from options on index) |
| Score layers on own targets, not price | Consistency score uses "agreement on **composite target** direction" (= SPX) |

**Impact:** Five of six layers partially collapse into price-linked proxies at minimum viable data.

### 4.6 Graph topology

| Document | Statement |
|----------|-----------|
| ARCHITECTURE §3.3 | "directed **and undirected** relationships" |
| DATABASE_SCHEMA | Directed edges only (`source_layer_id`, `target_layer_id`) |
| LAYER_DEFINITIONS matrix | Undirected strength implied; feedback listed separately |

**Impact:** Feedback edges may need two directed edges or undirected model; schema doesn't match architecture.

### 4.7 Series-to-layer assignment

| Document | Statement |
|----------|-----------|
| DATA_SOURCES | FRED serves L1–L6 (VIX, breadth, etc.) |
| series_catalog | Each series has **single** `layer_id` |
| Reality | VIX is used for L3; also volatility input for L5/L6 |

**Impact:** Provenance model cannot represent multi-layer observables without duplication or junction table (missing from schema).

### 4.8 Database schema internal error

`v_pending_forecasts` and `idx_lf_horizon` reference `outcome_recorded` on `layer_forecasts`, but `layer_forecasts` table definition has **no** `outcome_recorded` column (only `composite_forecasts` does).

**Impact:** Schema doc has internal inconsistency; outcome tracking for layer forecasts underspecified.

### 4.9 Phase 1 exit criteria

RESEARCH_ROADMAP Phase 1 exit: "All eight documents reviewed and internally consistent."

**This review finds they are not internally consistent.** Phase 1 exit criterion is not met.

---

## 5. Scanner Drift — Where the Model Becomes a Normal Technical Scanner

Scanner drift = the system devolves into ingesting price/macro indicators and outputting directional bias on an index, with extra labels.

### 5.1 High-risk drift vectors

| Vector | Evidence | Severity |
|--------|----------|----------|
| **Minimum viable data is price-heavy** | Phase 2: Yahoo for L5+L6; FRED VIX for L3; thin L4 | Critical |
| **Composite target = SPX direction** | Phase 4 primary target; edge criteria are composite directional | Critical |
| **L6 state schema** | trend, support/resistance, momentum, breadth — classic scanner fields | High |
| **L5 uncapped** | Correlation/factor regime from same Yahoo prices; can proxy technical | High |
| **Consistency scoring** | Rewards layers agreeing on SPX direction | High |
| **Buy-and-hold baseline** | Frames success as market timing | Medium |
| **CLI commands** | `umsm forecast` without mandated `umsm state` or `umsm graph` first | Medium |
| **Jupyter "scoring dashboard"** before system visualization | Phase 4 prioritizes forecast accuracy UI | Medium |
| **1W horizon** | Favors L3/L6 fast signals over slow L1/L2 system dynamics | Medium |

### 5.2 The failure mode (predicted)

```
Phase 2: ingest FRED + Yahoo
Phase 3: rule thresholds on macro + price
Phase 4: composite SPX forecast = weighted vote
Phase 5: learn weights → optimize SPX direction
Phase 6: report 57% directional accuracy → declare edge
```

Layers L1–L4 become **narrative labels** on macro features that don't meaningfully change the composite beyond L5/L6. The interaction graph becomes a **weighted voting mechanism**, not a system model. Recursive learning becomes **ensemble weight tuning**.

This is a macro-aware market scanner with post-hoc attribution stories.

### 5.3 What would NOT drift (but is underweighted in roadmap)

- System state snapshot as primary CLI output
- Interaction graph evolution as research deliverable
- Layer **state** forecast vs price forecast (predict credit cycle phase, not SPX)
- Cross-layer **dynamics** validation (did L1→L2 lag relationship hold?)
- Exogenous event registry
- Historical backfill of **states** without forecasts

---

## 6. Recommended Revisions

Revisions ordered by impact on restoring alignment with: **unified system model**, **recursive learning**, **price as output**, **not a trading bot**.

### 6.1 Reframe the primary artifact (Critical)

**Change:** Elevate `SystemSnapshot` (all layer states + interaction graph + regime + staleness map) to the **primary output**. Composite price forecast becomes **one derived output** among several (others: credit trajectory, recession probability, vol regime persistence).

**Add deliverable:** `umsm snapshot` is the default CLI command; `umsm forecast --target SPX` is explicit and secondary.

**Add success metric:** Researcher can describe market system state without mentioning price direction.

### 6.2 Split "system learning" from "forecast learning" (Critical)

**Current:** One loop optimizes edge weights from SPX outcomes.

**Proposed:** Two coupled loops:

| Loop | Optimizes | Outcome measured |
|------|-----------|------------------|
| **System loop** | Interaction edges, lag distributions, regime map | Did predicted **cross-layer dynamics** occur? (e.g., L1 tightening → L2 slowdown within lag window) |
| **Output loop** | Composite calibration for price (and other outputs) | SPX direction at horizon |

Recursive learning should **primarily** learn the system loop. Output loop is downstream validation, not the learning driver.

### 6.3 Fix layer contamination at data layer (Critical)

| Layer | Revision |
|-------|----------|
| L3 | De-emphasize VIX as T0; prioritize surveys, flows, positioning; treat VIX as **validation** not primary state |
| L4 | Remove price-derived earnings yield from T0; require FMP/SEC fundamentals before L4 claims independence |
| L5 | Redefine as "cross-layer statistical structure" — inputs must include **layer states**, not raw prices; price returns are L6 inputs only |
| L6 | Only layer permitted direct OHLCV; enforce in `series_catalog` |

Add `series_layer_map` many-to-many table if a series informs multiple layers as **context** vs **primary**.

### 6.4 Harden anti-scanner constraints (High)

- Cap **combined** L5+L6 regime weight at 0.35 (not L6 alone at 0.25)
- Disable composite price forecast until **redundancy test** passes (inter-layer state correlation < 0.85)
- Remove buy-and-hold as Phase 4 validation; replace with **persistence of system state** baseline
- Remove Sharpe of forecast returns from scoring
- Move 1W SPX horizon to Phase 5+; Phase 4 uses 1M/3M only (reduces short-term scanner behavior)

### 6.5 Make attribution honest (High)

- Defer "best layer / worst layer" in post-mortem until Shapley or equivalent is implemented; until then label as **heuristic rank**, not attribution
- Do not auto-adjust interaction weights from correlational interaction scores; require **lagged causal tests** (pre-specified: Granger or event-study on state changes)
- Document: "layer scores measure domain forecast accuracy, not causal contribution to price"

### 6.6 Resolve document contradictions (High)

| Issue | Fix |
|-------|-----|
| Regime count | Standardize on **5 regimes**; update edge criteria to "≥4 of 5" or reduce to 4 |
| Post-mortem phasing | Phase 4: scoring only; Phase 5: full post-mortem + learning |
| ARCHITECTURE diagram | Remove RL → layer modules arrow; RL → graph/weights/calibration only |
| LayerInput upstream_states | Restrict to forecast phase only; remove from state estimation |
| Undirected edges | Add `edge_pair_id` or model feedback as two directed edges with shared metadata |
| layer_forecasts outcome tracking | Add `outcome_recorded` column or document join through composite only |

### 6.7 Add missing system-model components (Medium)

| Component | Purpose |
|-----------|---------|
| `exogenous_events` table | Geopolitical, policy shocks, pandemics — manual + calendar |
| `system_invariants` doc | What should NOT change under learning (layer count, provenance rules) |
| `lag_observations` table | Track predicted L1→L2 lag vs realized lag |
| Redundancy report | Monthly: layer state correlation matrix, condition number of state vector |
| Narrative registry | L3 narrative enum validated against event tags, not auto-asserted |

### 6.8 Revise edge criteria (Medium)

Replace trading-adjacent gate with **system-model gate**:

1. ≥3 layer **domain** forecasts beat persistence (not random price direction)
2. ≥5 interaction edges show stable learned weight (|Δweight| < 0.02 over 50 cycles)
3. System loop accuracy > 0.55 on cross-layer dynamic predictions
4. Composite price calibration beats persistence (secondary)
5. Redundancy: no more than 2 layer pairs with state correlation > 0.85

Trading edge evaluation moves to explicit Phase 7 "downstream" — not Phase 6 success definition.

### 6.9 Phase 2 reorder (Medium)

**Current:** FRED → Yahoo → …  
**Revised:**

1. Schema + observation engine
2. FRED for L1/L2 only (establish slow layers first)
3. Layer 1 + Layer 2 state estimators before any price ingestion
4. Redundancy check
5. Then L3 (non-price sentiment), L4 (fundamentals API), L5 (layer-state inputs only), L6 (price last)

### 6.10 Tone and honesty pass (Low)

Remove or qualify:
- "Recursive learning converges" (replace with "may stabilize or oscillate")
- "Total cost $0" (replace with "licensable at $0; engineering and compliance cost non-zero")
- Phase 1 "complete" checkbox — mark **complete pending review revisions**

---

## 7. Assessment

### What Phase 1 got right

- Clear rejection of trading bot / scanner / signal generator as **product intent**
- Weather analogy correctly scoped as design template only
- Interaction graph as first-class entity (not implicit in ML)
- Explicit dissent tracking and hypothesis versioning concept
- Point-in-time data integrity and revision handling
- Honest acknowledgment of attribution difficulty (in ARCHITECTURE weaknesses)
- Kill criteria including "composite ≡ L6" are valuable guardrails
- Separation of structural vs calibration learning with human gates

### What Phase 1 got wrong

- **Implementation defaults contradict philosophy.** Minimum data path and SPX-centric scoring will produce a scanner despite disclaimers.
- **"Six independent layers" is not achievable** with the proposed T0 data stack; layers will be correlated price/macro proxies.
- **Recursive learning is underspecified** for system dynamics; overspecified for weight tuning on insufficient evidence.
- **Documents are not internally consistent** (regimes, post-mortem phasing, learner scope, schema errors).
- **Phase 1 over-architected** relative to validation plan — extensive schema and scoring before proving layers are non-redundant.
- **Edge criteria read like a trading system acceptance test**, undermining the research-platform framing.

### Can a unified market-system model be constructed?

**Maybe, but not on the current Phase 2–4 path without revision.**

The conceptual frame is sound. The planned execution collapses layers into correlated indicators and optimizes SPX direction. That is not a system model; it is an ensemble forecaster with discipline-themed feature groups.

### Can it eventually produce a measurable trading edge?

**Unknown and secondary.** If the system model cannot predict cross-layer dynamics better than persistence, no amount of composite SPX tuning will yield a durable edge. The docs correctly say edge is unknown — but then embed edge thresholds that will encourage premature conclusion.

---

## 8. Phase 1 Exit Recommendation (Superseded)

See **P0 Revision Status** and **Phase 1 Exit (Updated)** at top of document.

### Residual Risks Before Phase 2 Code

| Risk | Severity |
|------|----------|
| State-transition enum mapping across layers is underspecified | High |
| AAII scraping ToS / reliability | Medium |
| L5 stub may remain inert if Phase 3 gate criteria too strict | Medium |
| `dislocation` regime sparse samples | Medium |
| Shapley attribution still deferred | Medium |
| Exogenous shock layer still missing | High |
| Implementation drift if Yahoo piped to L5 "temporarily" | Critical |

---

## 9. Priority Revision Checklist

| Priority | Action | Status |
|----------|--------|--------|
| P0 | System snapshot as primary artifact | ✅ |
| P0 | Dual learning loops (system + output) | ✅ |
| P0 | Price data L6-only at T0; L5 stub | ✅ |
| P0 | Fix 5-vs-4 regime contradiction | ✅ |
| P1 | Combined L5+L6 weight cap | ✅ |
| P1 | Remove trading metrics (Sharpe, buy-and-hold gate) | ✅ |
| P1 | Fix schema errors; add series-layer junction | ✅ |
| P1 | Honest attribution labeling | ✅ |
| P2 | Exogenous events table | Pending |
| P2 | State-transition enum spec per edge | Pending |

---

*End of Phase 1 Review. P0 revisions applied 2026-06-23.*
