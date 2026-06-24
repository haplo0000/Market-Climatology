# UMSM Mission Lock

**Status:** Strategic alignment — authoritative for all development after this document  
**Effective:** Upon acceptance — **forecasting work is paused**  
**Inputs:** MVE 1.3 (frozen reference), Phase 2A–2E validation, P3-E0, P3-E1, `docs/PHASE_3_NULL_RESULTS_REVIEW.md`  
**Scope:** Mission and roadmap only — no code, no layer changes, no experiments, no `mve/` changes

---

## Final mission statement

> **UMSM exists to produce honest, explainable, daily market-state intelligence — a structured snapshot of how money, macro, psychology, activity, cross-layer structure, and price each read at a point in time — for research and risk awareness. It does not exist to generate forecasts, trading signals, or alpha unless and until pre-registered skill tests prove otherwise.**

---

## A. What is UMSM primarily?

**Primary:** **Market-state intelligence** (materialized as `SystemSnapshot`).

**Supporting roles (not primary):**

| Role | Classification |
|------|----------------|
| **Research** | **Required** — hypothesis testing, validation, episode replay, measure-first discipline |
| **Market-state intelligence** | **Required** — the product |
| **Forecasting** | **Optional and currently paused** — not disproven in principle, **disproven in practice** for tested targets (P3-E0, P3-E1) |
| **Trading** | **Out of scope** — not optional; excluded |

UMSM is **not** primarily forecasting, trading, or alpha generation. It is a **research platform whose deliverable is defensible state description**.

---

## B. Required vs optional

| Capability | Status |
|------------|--------|
| Daily ingest and observation integrity | **Required** |
| Six-layer state estimation (frozen rule versions) | **Required** |
| `SystemSnapshot` build (layers + regime + dissent + staleness) | **Required** |
| `umsm report` / snapshot inspection CLI | **Required** |
| Episode and crisis replay documentation | **Required** |
| Read-only validation and skill measurement (when explicitly approved) | **Required** as *process*; **optional** as *ongoing program* while paused |
| Forecast composer | **Optional** — **paused** until positive pre-registered skill |
| `umsm forecast` / composite predictions | **Optional** — **paused** |
| Interaction weight learning | **Optional** — **not started** |
| Recursive learner tied to outcomes | **Optional** — **not started** |
| Trading, execution, position sizing | **Prohibited** |
| Modifications to `mve/` | **Prohibited** |

---

## C. If UMSM never predicts better than baseline, can it still succeed?

**Yes — under the locked mission.**

**Why:**

- Phase 2E showed snapshots can be **plausible on stress episodes** (G3 PASS) and **internally structured** (L5 meta, dissent_map) without any forecast.
- P3-E0 and P3-E1 showed **layer-native baselines beat cross-layer predictors** — the system **describes** states that are **autocorrelated**; it does not yet **integrate** them for forward use.
- Success was never measured as beat-the-market in validation; it was measured as **state fidelity, independence documentation, and honest null results**.

**No — if stakeholders require prediction or alpha as the success criterion.** In that case the project has already failed the implicit goal and should be abandoned or reframed (see §E).

---

## D. If UMSM describes conditions accurately but never generates alpha, is that mission success?

**Yes — for the locked mission.**

Accurate, stale-aware, dissent-preserving **description** of market subsystems is the **defined product**. Alpha was explicitly excluded from MODEL_INTELLIGENCE metrics and Phase 2E gates.

**Caveat:** “Accurate” is not fully proven forever — it is **supported** by 2E episode plausibility, MVE parity on comparable dates (27/27 L1/L2/L6), and process discipline. It is **not** proven that discrete rule phases capture all economically relevant variation. Description can be **useful and honest** without being **complete** or **predictive**.

Describing without alpha is **mission success**. Describing **wrongly** while claiming success is **mission failure**.

---

## E. What would cause abandonment?

| Trigger | Rationale |
|---------|-----------|
| **Stakeholders require alpha/forecast skill and will not accept descriptive intelligence** | Mission mismatch; two null skill tests (P3-E0, P3-E1) provide no basis to continue forecasting track |
| **Repeated pressure to tune rules to pass gates** | Violates Rule V1; destroys research integrity |
| **MVE parity breaks on comparable dates** (true port drift, not admin date gap) | L1/L2/L6 foundation is falsified |
| **Snapshots routinely fail episode plausibility** on known stress windows | Core descriptive claim collapses |
| **Team ships trading signals or P&L metrics as UMSM outputs** | Scope violation; project identity lost |
| **No maintainer use** — snapshots built but never consulted for decisions or research | Zombie project |
| **Honest assessment: coarse rule phases cannot improve** and no gated plan for Stage 2 data / versioned estimators | Intellectual dead end *if* the only remaining goal was prediction |

**Not grounds for abandonment alone:**

- P3-E0 and P3-E1 null results (they narrow claims, not kill the core mission)
- G5 administrative MVE date gap (documented in 2E adjudication)
- G4 L5 low `aligned` share (conditional, documented)
- Forecasting pause (this document)

---

## 1. Primary mission

**Produce and maintain a daily `SystemSnapshot` that truthfully represents six subsystem views of the market** — money & credit (L1), macro (L2), psychology (L3), business activity (L4), cross-layer structure (L5), technical structure (L6) — plus regime classification, staleness, and dissent.

**Success criterion:** A reader can answer, for any date: *What did each subsystem look like? Where did layers agree or conflict? How stale was the evidence?* — without requiring a price forecast.

---

## 2. Secondary missions

| # | Mission | Notes |
|---|---------|-------|
| S1 | **Research discipline** | Measure before tune; publish null results; pre-register tests |
| S2 | **Episode intelligibility** | Crisis windows produce coherent multi-layer narratives |
| S3 | **Port fidelity** | UMSM L1/L2/L6 remain faithful to frozen MVE 1.3 logic on comparable dates |
| S4 | **Architecture honesty** | Document overlap (L2–L4 INDPRO, L3–L6 dissent) without pretending independence |
| S5 | **Optional skill inquiry** | **Paused** — when resumed, single-hypothesis tests only; no composer until pass |

Secondary missions **support** the snapshot; they do not replace it.

---

## 3. What success looks like

| Dimension | Success indicator |
|-----------|-------------------|
| **Operational** | Snapshots build daily; `umsm report` reflects all six active layers |
| **Descriptive** | Stress episodes rate Plausible or Mixed (2E G3); no routine Implausible states in known crises |
| **Structural** | L5 `dissent_map` populated; fragmentation labels match visible layer splits (e.g., fear + uptrend) |
| **Integrity** | No gate-gaming; no `mve/` writes; parity maintained on overlapping dates |
| **Intellectual** | Claims match evidence — “describes well” where proven; “does not predict yet” where null |
| **User** | Researchers, risk reviewers, or strategists **use** snapshots to frame context before judgment |

Success does **not** require: beating persistence, Brier improvement, forecast composer, or trading profitability.

---

## 4. What failure looks like

| Dimension | Failure indicator |
|-----------|-------------------|
| **False precision** | Discrete phases imply certainty the data does not support |
| **Prediction creep** | Marketing UMSM as a forecaster after P3-E0/P3-E1 nulls |
| **Trading creep** | Signals, entries, exits, Sharpe, win rate in repo or docs |
| **Tuning to pass** | Layer threshold changes motivated by skill tests or episodes |
| **Integration fiction** | Claiming L1 “leads” L2 or full snapshot “predicts” L6 without new skill evidence |
| **Stale blindness** | Daily snapshots present month-old macro as fresh without staleness visibility |
| **MVE betrayal** | Silent drift of L1/L2/L6 from frozen port logic |
| **Ignoring nulls** | Proceeding to forecast composer because architecture diagram includes `Forecast Composer` |

Failure is **misrepresenting what the system does**, not **failing to predict**.

---

## 5. What UMSM is

| Statement | Grounding |
|-----------|-----------|
| A **daily market-state intelligence system** | Architecture §1.1; 2E CONDITIONAL ACCEPT |
| A **six-layer rule-based observatory** with meta-layer L5 | Phase 2A–2D delivery |
| A **research platform** with frozen MVE foundation for L1/L2/L6 | `mve/` untouched; 27/27 parity on comparable dates |
| A **snapshot-first** tool — `SystemSnapshot` is the primary artifact | Phase 1/2 design intent |
| A system that **preserves dissent** (L3–L6, L5 fragmentation) rather than averaging it away | 2E overlap; E8 sanity |
| A system that **documents null results** as valid outcomes | P3-E0, P3-E1 |

---

## 6. What UMSM is not

| Statement | Grounding |
|-----------|-----------|
| **Not** a trading system | Phase 1 review; all phase gates |
| **Not** an alpha generator (today) | P3 nulls; no skill confirmed |
| **Not** a validated forecaster | P3-E0 0/5 vs L6-only; P3-E1 0/5 vs L2-only |
| **Not** proof that six layers are six independent predictors | G1 passed on ρ; cross-layer **forecast** skill absent |
| **Not** a machine-learning price ensemble in disguise | PHASE_1_REVIEW critique; skill tests designed to avoid this |
| **Not** a complete macro model | Monthly staleness; sparse L1 contraction; Stage 1 rules only |
| **Not** mutable frozen evidence | `mve/` is reference, not live platform |
| **Not** allowed to rewrite failed hypotheses as successes | Mission lock forbids |

---

## 7. Future development priorities (12-month roadmap)

**Forecasting: PAUSED.** No composer, no `umsm forecast` product work, no skill experiments unless explicitly unfrozen by a future mission amendment.

### Months 1–3: Stabilize and align

| Priority | Action |
|----------|--------|
| P1 | Adopt this mission lock as gate for all PRs |
| P2 | Close G5 admin gap (MVE date to 2026-06-24 **or** parity list amendment) — reference hygiene only |
| P3 | Snapshot reliability: ingest cadence, build failures, `umsm report latest` as default workflow |
| P4 | Publish **staleness policy** decision (forward-fill honesty vs macro cadence subsampling) — doc + optional config, not rule tuning |
| P5 | Archive Phase 3 null results in onboarding README path |

### Months 4–6: Descriptive depth

| Priority | Action |
|----------|--------|
| P6 | **Episode library** — extend 2E E1–E8 format; one page per crisis with snapshot exports |
| P7 | **Dissent/regime reporting** — surface L5 fragmentation, L3–L6 dissent in report output (read-only) |
| P8 | L4 naming/doc clarity (`business_activity` vs `corporate_health`) — **documentation only** per 2E remediation |
| P9 | VIX context-only policy — document permanent role or removal path (2E open item) |

### Months 7–9: Data and foundation (no forecast)

| Priority | Action |
|----------|--------|
| P10 | **Stage 2 ingest plan** (AAII, NFIB, COT) — planning only; gated; does not start without mission amendment |
| P11 | Observation vintage / revision policy document |
| P12 | Regression tests: snapshot build, MVE parity spot-checks on fixed dates |

### Months 10–12: Reassess

| Priority | Action |
|----------|--------|
| P13 | **Mission review** — has descriptive intelligence been used? Any integrity violations? |
| P14 | **Forecast unfrozen?** Only if: (a) new pre-registered hypothesis approved, (b) measure-only test passes, (c) this document amended. Default: **remain paused** |
| P15 | Decision: continue descriptive-only, invest in Stage 2 observatories, or **abandon** if §E triggers met |

---

## 8. Prohibited drift

The following are **explicit violations** of mission lock:

| # | Drift | Consequence |
|---|-------|-------------|
| D1 | Implementing forecast composer or `umsm forecast` while paused | Revert / block |
| D2 | Any trading, scanning, execution, P&L, Sharpe, win-rate framing | Revert / block |
| D3 | Layer rule or threshold changes to improve skill tests or episodes | Revert / block |
| D4 | Writes to `mve/` | Revert / block |
| D5 | Claiming L1 leads L2 or snapshot predicts L6 without new passing skill test | Doc correction required |
| D6 | SPX direction as primary success metric | Revert / block |
| D7 | Interaction weight learning or recursive learner without mission amendment | Pause implementation |
| D8 | “We'll tune later” as excuse to ship predictive language in product | Reject |
| D9 | Resuming skill tests without written unfrozen scope | Reject |
| D10 | Buying-and-holding or benchmark comparison as validation gate | Reject |

---

## Evidence summary (facts, not narrative)

| Source | Fact used in lock |
|--------|-------------------|
| **MVE** | L1/L2/L6 frozen reference; parity 27/27 on comparable dates |
| **Phase 2A–2D** | Six layers active; snapshots end-to-end; L5 dissent_map live |
| **Phase 2E** | G1–G3, G6–G7 pass; G4 conditional (L5 low alignment); G5 admin gap |
| **P3-E0** | Full snapshot 0/5 vs L6-only for L6 transition (21d) |
| **P3-E1** | L1-only 0/5 vs L2-only for L2 deterioration (3m) |
| **Null review** | Cross-layer forecast skill not demonstrated; pivot/pause recommended |

---

## Lock declaration

1. **Primary mission** is market-state intelligence, not forecasting or trading.  
2. **Forecasting work is paused** until mission amendment after a passing pre-registered skill test.  
3. **Null skill results stand** — no remediation, no tuning.  
4. **Success** is honest, used, episode-coherent snapshot description.  
5. **Failure** is predictive or trading language without evidence, or integrity violations.  
6. **12-month plan** invests in descriptive quality, documentation, and reassessment — not composer.

**Signed by project:** This document governs UMSM development until explicitly superseded.

---

## References

- `docs/ARCHITECTURE.md`
- `docs/PHASE_2E_FINAL_ADJUDICATION.md`
- `docs/PHASE_3_NULL_RESULTS_REVIEW.md`
- `docs/P3_E0_REPORT.md`
- `docs/P3_E1_REPORT.md`
- `docs/MODEL_INTELLIGENCE_METRICS.md`
- `docs/PHASE_1_REVIEW.md`
- `mve/` — frozen validation evidence
