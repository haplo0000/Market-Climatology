# Research Roadmap — UMSM

**Purpose:** Phased plan from architecture to operational research platform. Each phase has entry criteria, deliverables, exit criteria, and explicit risks.

---

## Roadmap Overview

```
Phase 1: Architecture & Design          ← COMPLETE (P0 applied)
Phase 2: Foundation & Data Ingestion
Phase 3: Layer State Estimation
Phase 4: Forecasting & Scoring
Phase 5: Recursive Learning Loop
Phase 6: System Model Validation
Phase 7: Trading Edge & Downstream (gated)
```

**Estimated timeline:** Phase 2–4 are the critical path (~3–6 months part-time). Phase 5–6 are ongoing research.

---

## Phase 1: Architecture & Design ✅

### Objective
Define the complete system architecture, layer boundaries, data requirements, scoring methodology, learning framework, and database design before writing code.

### Deliverables
- [x] README.md
- [x] docs/ARCHITECTURE.md
- [x] docs/LAYER_DEFINITIONS.md
- [x] docs/RESEARCH_ROADMAP.md
- [x] docs/DATA_SOURCES.md
- [x] docs/SCORING_FRAMEWORK.md
- [x] docs/RECURSIVE_LEARNING.md
- [x] docs/DATABASE_SCHEMA.md

### Exit Criteria
- Phase 1 documents reviewed; P0 revisions applied (see PHASE_1_REVIEW.md)
- Critical weaknesses documented
- Phase 2 scope agreed

### Risks Identified
- Over-architecture before validation
- Layer boundaries may need revision after first data ingestion
- Attribution problem may be harder than anticipated

---

## Phase 2: Foundation & Data Ingestion

### Objective
Stand up persistence, implement observation engine, ingest one canonical data source per layer.

### Entry Criteria
- Phase 1 documents complete
- Development environment configured
- At least 3 data source API keys obtained (see DATA_SOURCES.md)

### Deliverables

| # | Deliverable | Priority |
|---|-------------|----------|
| 2.1 | PostgreSQL + TimescaleDB instance with schema from DATABASE_SCHEMA.md | P0 |
| 2.2 | Project structure: `src/`, `tests/`, `config/`, `scripts/` | P0 |
| 2.3 | Configuration system (env vars, layer config YAML) | P0 |
| 2.4 | Observation engine: ingest → normalize → store | P0 |
| 2.5 | One data connector per layer (minimum viable) | P0 |
| 2.6 | Data quality checks (missing, stale, outlier flags) | P1 |
| 2.7 | CLI: `umsm snapshot` (default), `umsm ingest`, `umsm status`, `umsm query` | P0 |
| 2.8 | Provenance logging for all ingested data | P0 |
| 2.9 | Daily materialized `system_snapshots` table + composer job | P0 |
| 2.10 | L5 stub writer (placeholder state, no external fetch) | P0 |
| 2.11 | `series_layer_map` for multi-layer series assignment | P1 |

### Per-Layer Minimum Data (Phase 2)

| Layer | Minimum Source | Rationale |
|-------|---------------|-----------|
| L1 | FRED (rates, spreads, NFCI) | Free, reliable, comprehensive |
| L2 | FRED (GDP, CPI, unemployment, PMI) | Same API, macro core |
| L3 | AAII sentiment + CFTC COT | Non-price psychology/positioning |
| L4 | FRED (corporate profits, corp debt) | Aggregate fundamentals; no price-derived yield |
| L5 | **Stub only** — no external data | Placeholder until L1–L4, L6 states exist |
| L6 | Yahoo Finance (index OHLCV) | **Only layer permitted T0 price data** |

### Exit Criteria
- All 6 layers have daily records (L5 as explicit placeholder state)
- L1, L2, L3, L4, L6 receiving observations per schedule
- **Daily materialized `system_snapshots`** produced
- Data visible via `umsm snapshot` and `umsm query`
- Provenance traceable for any stored observation
- No forecasting logic exists yet
- **Redundancy report** runnable (layer state correlation matrix)

### Risks
- API rate limits delay ingestion
- Data license restrictions on redistribution
- Frequency mismatch makes "current snapshot" hard to define

### Duration Estimate
4–6 weeks

---

## Phase 3: Layer State Estimation

### Objective
Each layer module estimates subsystem state from observations. No composite forecasting yet.

### Entry Criteria
- Phase 2 exit criteria met
- 30+ days of ingested data per layer

### Deliverables

| # | Deliverable | Priority |
|---|-------------|----------|
| 3.1 | Layer state schemas (Pydantic models per layer) | P0 |
| 3.2 | Layer 1 state estimator (rule-based V1) | P0 |
| 3.3 | Layer 2 state estimator (rule-based V1) | P0 |
| 3.4 | Layer 3 state estimator (rule-based V1) | P0 |
| 3.5 | Layer 4 state estimator (rule-based V1) | P0 |
| 3.6 | Layer 5 state estimator — **activate after L1–L4, L6 validated**; reads layer states | P0 |
| 3.7 | Layer 6 state estimator (rule-based V1) | P0 |
| 3.8 | Regime classifier (coarse, rule-based) | P1 |
| 3.9 | CLI: `umsm snapshot`, `umsm state`, `umsm state --layer N` | P0 |
| 3.10 | State history storage and retrieval | P0 |
| 3.11 | Jupyter notebook: visualize layer states over time | P1 |

### Design Constraints
- **Rule-based first** — explicit thresholds, documented logic, no ML black boxes
- **Confidence scores** — every state includes confidence with stated basis
- **Staleness propagation** — state reflects data age honestly

### Exit Criteria
- Daily layer state snapshots for L1–L4, L6; L5 active or stub documented
- **Daily materialized system snapshots** with full provenance
- States are human-interpretable (a researcher can read and evaluate them)
- **Redundancy report**: no layer pair correlation > 0.85 without documented explanation
- State history queryable for 30+ day window
- Regime classification running (5 regimes)

### Validation Activities
- Manual review: do layer states match expert intuition for known historical periods?
- Test against 2020 COVID, 2022 rate hikes, 2023 banking stress
- Document cases where layer state is clearly wrong

### Risks
- Rule-based estimators too simplistic
- Threshold selection is arbitrary without scoring feedback (addressed in Phase 4)
- Layer states may be trivially derivable from each other (redundancy)

### Duration Estimate
4–6 weeks

---

## Phase 4: Forecasting & Scoring

### Objective
Layers produce forecasts; composite forecast composed; outcomes tracked; scoring operational.

### Entry Criteria
- Phase 3 exit criteria met
- 60+ days of layer state history

### Deliverables

| # | Deliverable | Priority |
|---|-------------|----------|
| 4.1 | Layer forecast schemas | P0 |
| 4.2 | Per-layer forecast generators (rule-based V1) | P0 |
| 4.3 | Interaction graph (seed from hypothesis matrix) | P0 |
| 4.4 | Forecast composer with dissent tracking | P0 |
| 4.5 | Outcome tracker (scheduled, per forecast horizon) | P0 |
| 4.6 | Scoring engine per SCORING_FRAMEWORK.md | P0 |
| 4.7 | CLI: `umsm forecast`, `umsm score`, `umsm postmortem` | P0 |
| 4.8 | First 30 forecast-outcome cycles completed | P0 |
| 4.9 | Scoring dashboard (Jupyter or simple web) | P1 |

### Forecast Horizons (V1)
- 1 month
- 3 months

(1-week SPX horizon deferred to Phase 5+ to reduce scanner drift.)

### Targets (V1)
- **System loop:** state-transition predictions on interaction edges (primary)
- S&P 500 (SPX) — derived output forecast (gated by redundancy report)
- 10-Year Treasury Yield — secondary derived output
- VIX — tertiary derived output

### Exit Criteria
- 30+ completed state-transition prediction → outcome → score cycles
- 30+ derived output forecast cycles (if redundancy gate passed)
- System-loop and output-loop scores computed separately
- Scoring results stored and queryable
- **No full post-mortem engine yet** — Phase 5 deliverable

### Validation Activities
- Compare system-loop score vs state persistence baseline
- Compare layer domain scores — which layers add independent information?
- Test dissent signal on output track
- **Do not** use buy-and-hold as primary validation

### Risks
- 30 cycles insufficient for statistical significance
- Forecast horizons overlap, creating correlated errors
- Scoring framework may not differentiate layer contributions

### Duration Estimate
6–10 weeks (includes waiting for outcomes)

---

## Phase 5: Recursive Learning Loop

### Objective
Implement dual-loop learning: system loop (state transitions) primary; output loop (forecast calibration) secondary. Full post-mortem engine.

### Entry Criteria
- Phase 4 exit criteria met
- 90+ scored state-transition cycles
- 60+ scored output forecast cycles (if enabled)
- Scoring data shows meaningful variance across layers

### Deliverables

| # | Deliverable | Priority |
|---|-------------|----------|
| 5.1 | Post-mortem engine (automated decomposition) | P0 |
| 5.2 | Interaction weight updater (bounded, evidence-gated) | P0 |
| 5.3 | Layer confidence calibrator | P1 |
| 5.4 | Hypothesis versioning (A/B test hierarchy structures) | P1 |
| 5.5 | Human approval workflow for structural changes | P0 |
| 5.6 | Learning audit log | P0 |
| 5.7 | Walk-forward validation framework | P1 |
| 5.8 | CLI: `umsm learn`, `umsm propose`, `umsm approve` | P0 |
| 5.9 | 3+ learning cycles completed with documented adjustments | P0 |

### Exit Criteria
- Interaction weights have changed based on evidence (not just initialized)
- Post-mortems identify layer contributions with documented accuracy
- No overfitting detected in walk-forward validation
- Human approval gate tested for structural changes

### Validation Activities
- Compare V1 hypothesis weights vs learned weights — do they diverge meaningfully?
- Out-of-sample test: do learned weights improve forecast calibration?
- Regime-conditional analysis: do optimal weights differ by regime?

### Risks
- Recursive overfitting (see RECURSIVE_LEARNING.md mitigations)
- Insufficient data for reliable weight estimation
- Learned weights may be uninterpretable if constraints are too loose

### Duration Estimate
8–12 weeks

---

## Phase 6: System Model Validation

### Objective
Determine whether the unified **system model** is valid. Document where it fails. Trading edge is explicitly Phase 7 downstream.

### Entry Criteria
- Phase 5 exit criteria met
- 200+ scored state-transition cycles
- System-loop learning has stabilized (weight changes diminishing)

### Edge / Validation Criteria (Pre-Registered)

See SCORING_FRAMEWORK.md Model Validation Gates (G1–G6). Summary:

| Gate | Criterion |
|------|-----------|
| G1 | system_loop_score > 0.55 on ≥ 10 edges (N ≥ 30) |
| G2 | ≥ 3 layer domain forecasts beat persistence |
| G3 | Learned edge weights stable |
| G4 | Redundancy: ≤ 2 unexplained layer-pair correlations > 0.85 |
| G5 | Output calibration beats persistence (secondary) |
| G6 | High-dissent outputs have lower accuracy |
| G7 | Regime stability: system-loop score positive in ≥ 4 of 5 regimes (`dislocation` exempt if N < 20) |

### Deliverables

| # | Deliverable | Priority |
|---|-------------|----------|
| 6.1 | System model validation report (G1–G7) | P0 |
| 6.2 | Layer domain contribution analysis | P0 |
| 6.3 | Regime-conditional system-loop breakdown | P0 |
| 6.4 | Failure mode catalog | P0 |
| 6.5 | Go/no-go on system model | P0 |
| 6.6 | Phase 7 spec (only if G1–G4 pass) | P1 |

**If gates are not met**, the platform still succeeds — it documents where unified modeling breaks down.
- System model validation report complete (G1–G6)
- Go/no-go on **system model** documented
- Phase 7 spec drafted only if G1–G4 pass

### Duration Estimate
4–8 weeks

---

## Phase 7: Trading Edge & Downstream (Out of Scope Until Phase 6 Passes)

Trade construction, position sizing, execution requirements. **Only entered if Phase 6 system model validation passes.**

---

## Cross-Phase Concerns

### Data Accumulation Timeline

| Milestone | Calendar Time | Forecast Cycles (1M horizon) |
|-----------|--------------|------------------------------|
| Phase 2 complete | Month 1–2 | 0 |
| Phase 3 complete | Month 3–4 | 0 |
| Phase 4 first forecast | Month 4 | 0 |
| Phase 4 exit (30 cycles) | Month 7–8 | 30 |
| Phase 5 exit (90 cycles) | Month 10–12 | 90 |
| Phase 6 exit (200 cycles) | Month 14–18 | 200 |

**Reality check:** Phase 4–6 are partially time-gated by forecast horizons. Parallel work on infrastructure and analysis can proceed while waiting for outcomes.

### Parallel Workstreams

While waiting for forecast outcomes:
- Expand data sources per layer
- Build visualization and reporting tools
- Historical backfill: run state estimators on historical data
- Sensitivity analysis on rule-based thresholds
- Literature review: validate layer definitions against academic frameworks

### Kill Criteria (When to Stop)

| Signal | Action |
|--------|--------|
| Layer states are trivially redundant (> 0.9 correlation across all layers) | Redesign layer boundaries |
| No layer scores above 50% after 100 cycles | Revisit layer estimators fundamentally |
| Learned weights oscillate without converging | Tighten learning constraints or reduce model complexity |
| Composite forecast ≡ Layer 6 forecast | Architecture has failed — L5+L6 dominating |
| L5 stub past Phase 3 gate without activation plan | L5 indefinitely inert |
| 18 months with no edge and no learning improvement | Document findings; consider pivot to subset model |

---

## Phase 2 Implementation Order (Next Actions)

When code begins, implement in this order:

1. Database schema migration scripts (including `system_snapshots`, `series_layer_map`)
2. Configuration and project skeleton
3. FRED data connector (L1, L2, L4 only)
4. COT + AAII connectors (L3 — non-price)
5. Observation engine with provenance
6. Layer 1 + Layer 2 state estimators (slow layers first)
7. Layer 3 + Layer 4 state estimators
8. Yahoo connector (**L6 only**)
9. Layer 6 state estimator
10. L5 stub writer + daily snapshot composer
11. CLI: `umsm snapshot` as default command
12. Redundancy report (layer state correlation matrix)
13. Integration test: observation → state → snapshot pipeline

---

## Success Definition (Whole Project)

UMSM succeeds as a research platform if it can answer, with evidence:

1. **Can market subsystems be decomposed into six meaningful layers?**
2. **Do layers provide independent information, or are they redundant?**
3. **Can cross-layer interactions be parameterized and learned?**
4. **Does recursive learning improve system-loop scores over time?**
5. **Can the model score state transitions independently of price?**
6. **Does a unified model outperform any single layer in domain scoring?**

Trading edge is Phase 7 — not a Phase 6 requirement.
