# UMSM Architecture — Version 1

**Document type:** Systems architecture  
**Scope:** Research platform design. No implementation code in Phase 1.

---

## 1. Design Philosophy

### 1.1 Model the System, Not the Outcome

The platform's **primary artifact** is the **SystemSnapshot**: a daily materialized record of all layer states, the interaction graph, regime classification, staleness map, and cross-layer dissent. Price forecasts are **derived outputs** — one of several downstream products (others: credit trajectory, recession probability, vol regime persistence).

Composite price forecast is explicitly secondary to system state. A researcher must be able to describe the market system without referencing price direction.

### 1.1.1 What We Optimize For

| Priority | Objective |
|----------|-----------|
| 1 | **System state fidelity** — does the snapshot accurately represent subsystem conditions? |
| 2 | Explainability — can we say *why* a forecast was made? |
| 3 | Attribution — can we say *which layer* contributed? (heuristic until Shapley) |
| 4 | **System-loop accuracy** — do predicted state transitions occur? |
| 5 | Calibration — are stated probabilities accurate? |
| 6 | Stability — do learned weights persist across regimes? |
| 7 | Accuracy — is the output forecast directionally/quantitatively correct? |

Output accuracy is deliberately **last**. A highly accurate price forecast that does not improve cross-layer state-transition prediction defeats the purpose of UMSM.

### 1.2 Probabilities Over Certainties

Every layer output is a **distribution or confidence-scored state**, never a binary signal. The composite forecast is a **probability-weighted synthesis**, not a conviction score.

### 1.3 Hypothesis, Not Dogma

The linear layer hierarchy is stored as a **testable hypothesis** (`hypothesis_id`, `version`, `active`). The interaction graph can contradict it. When it does, that is a research finding, not a bug.

---

## 2. System Context

```mermaid
flowchart TB
    subgraph External["External World"]
        CB[Central Banks & Fiscal Authorities]
        ECON[Economy & Labor Markets]
        MKT[Market Participants]
        CO[Corporations]
        PX[Price Formation Process]
    end

    subgraph UMSM["UMSM Research Platform"]
        OBS[Observation Engine]
        L1[Layer 1: Money & Credit]
        L2[Layer 2: Macroeconomics]
        L3[Layer 3: Psychology]
        L4[Layer 4: Companies]
        L5[Layer 5: Quantitative]
        L6[Layer 6: Technical]
        IG[Interaction Graph]
        SS[System Snapshot Composer]
        FC[Forecast Composer]
        TR[Outcome Tracker]
        PM[Post-Mortem Engine]
        RL[Recursive Learner]
        DB[(Persistence Layer)]
    end

    subgraph Downstream["Downstream (Out of Scope V1)"]
        TRD[Trade Construction]
        RISK[Risk Management]
        EXEC[Execution]
    end

    CB --> OBS
    ECON --> OBS
    MKT --> OBS
    CO --> OBS
    PX --> OBS

    OBS --> L1 & L2 & L3 & L4 & L6
    L1 & L2 & L3 & L4 & L5 & L6 --> SS
    L1 & L2 & L3 & L4 & L5 & L6 --> IG
    SS --> DB
    IG --> FC
    FC --> TR
    TR --> PM
    PM --> RL
    RL --> IG
    RL -.->|calibration only| L1 & L2 & L3 & L4 & L5 & L6

    L1 & L2 & L3 & L4 & L5 & L6 & IG & SS & FC & TR & PM --> DB

    FC -.->|forecast output| TRD
    TRD --> RISK --> EXEC
```

---

## 3. Core Components

### 3.1 Observation Engine

**Purpose:** Ingest raw data, normalize timestamps, apply quality checks, and emit layer-specific observations.

**Responsibilities:**

- Multi-frequency alignment (real-time → annual)
- Revision handling (macro data gets revised; store both initial and revised)
- Provenance tracking (source, ingestion time, transformation log)
- Missing data flagging (absence of data is information)

**Non-responsibilities:**

- Forecasting
- Scoring
- Layer weighting

### 3.2 Layer Modules (×6)

Each layer module is a **state estimator**, not a predictor (in early phases). It answers: *"Given current observations, what is the state of this subsystem?"*

**Standard interface (conceptual):**

```
LayerInput (state estimation — L1, L2, L3, L4, L6):
  - observations: LayerObservation[]
  - context: RegimeContext

LayerInput (state estimation — L5 Phase 3+):
  - upstream_layer_states: LayerState[] from L1–L4, L6
  - context: RegimeContext

LayerInput (forecast generation only):
  - observations: LayerObservation[]
  - context: RegimeContext
  - upstream_states: LayerState[] (read-only context)

LayerOutput:
  - state: LayerState (structured, versioned schema)
  - state_confidence: float [0,1]
  - state_timestamp: datetime
  - contributing_factors: FactorAttribution[]
  - layer_forecast: LayerForecast | null (Phase 3+)
```

Each layer maintains its own internal logic. The platform does not mandate *how* a layer estimates state — only *what* it must emit.

**L5 Phase 2 exception:** L5 emits placeholder state only (`status: awaiting_upstream_layers`). No external data. No fabricated quant output.

### 3.3 System Snapshot Composer

**Purpose:** Materialize the **primary platform artifact** — one `SystemSnapshot` per calendar day.

**Responsibilities:**
- Aggregate latest layer states (L1–L6, including L5 stub or active state)
- Embed interaction graph as-of snapshot time (edge weights, types, lag ranges)
- Attach regime classification + confidence
- Build staleness map (per-layer `staleness_hours`, warning/invalid flags)
- Compute dissent map (cross-layer disagreements on phase/direction)
- Persist to `system_snapshots` (immutable once written for that date)

**Output schema:**

```
SystemSnapshot:
  - snapshot_id: uuid
  - snapshot_date: date (unique; one per day)
  - as_of: datetime
  - regime: RegimeContext
  - layer_states: LayerState[6]
  - interaction_graph: InteractionGraphSnapshot
  - staleness_map: dict[layer_id → staleness_info]
  - dissent_map: DissentEntry[]
  - hypothesis_version: string
  - l5_status: enum [stub, active]
```

**CLI:** `umsm snapshot` is the **default command** — inspect today's system state before any forecast.

### 3.4 Interaction Graph

**Purpose:** Represent directed and undirected relationships between layers.

**Edge properties:**

| Property | Description |
|----------|-------------|
| `source_layer` | Origin layer |
| `target_layer` | Destination layer |
| `interaction_type` | `causal`, `feedback`, `correlational`, `hypothesized` |
| `weight` | Current estimated strength [-1, 1] |
| `weight_confidence` | Confidence in the weight estimate |
| `lag_distribution` | Expected lag (e.g., credit → macro: 3–12 months) |
| `regime_conditional` | Weight may vary by regime |
| `evidence_count` | Number of post-mortems supporting this edge |

**Critical design choice:** The interaction graph is a **first-class persisted entity**, not an emergent property of a neural network. Weights change through the recursive learning loop with full audit trail.

### 3.5 Forecast Composer

**Purpose:** Synthesize layer states and interaction graph into **derived forecasts**. Price direction is one output type, not the default product.

**Gate:** Composite price forecasts are **disabled** until redundancy report passes (no unexplained layer-pair correlation > 0.85).

**V1 approach (simple, intentional):**

1. Each layer produces an independent directional/level forecast with confidence
2. Interaction graph weights modulate cross-layer consistency checks
3. Inconsistencies (e.g., Layer 1 bullish credit, Layer 4 deteriorating fundamentals) are **flagged, not resolved**
4. Composite forecast includes explicit **dissent map** — which layers disagree and by how much

**Output schema:**

```
CompositeForecast:
  - forecast_id
  - horizon: duration
  - target: instrument | index | regime
  - distribution: ProbabilityDistribution
  - layer_contributions: LayerContribution[]
  - interaction_effects: InteractionEffect[]
  - dissent_score: float
  - regime_context: RegimeContext
  - hypothesis_version: string
```

### 3.6 Outcome Tracker

**Purpose:** Record what actually happened after a forecast horizon elapses.

**Tracks:**

- Realized price/path
- Realized macro prints
- Realized sentiment shifts
- Realized credit spreads
- Any layer-relevant outcome at forecast horizon

**Key principle:** Outcomes are tracked **per layer and per composite**, not just at the price level.

### 3.7 Post-Mortem Engine

**Purpose:** Compare prediction vs reality and decompose error.

**Produces:**

- Layer-level hit/miss with magnitude
- Interaction-level hit/miss (did the predicted cross-layer dynamic occur?)
- Regime classification at forecast time vs outcome time
- Narrative summary (human-readable, template-driven in V1)

### 3.8 Recursive Learner (Dual Loops)

**Purpose:** Two coupled learning loops with different objectives:

| Loop | Primary driver | What it learns | Outcome measured |
|------|---------------|----------------|------------------|
| **System loop** (primary) | State-transition accuracy | Interaction edge weights, lag distributions, regime map | Did predicted **layer state transitions** occur within lag window? |
| **Output loop** (secondary) | Forecast calibration | Composite confidence scaling, regime output weights | Did derived forecasts (price, credit, etc.) calibrate? |

The system loop **must not** be driven solely by SPX outcomes. Output loop validates downstream products; it does not replace system-loop learning.

**Constraints (anti-overfitting):**

- Minimum evidence threshold before weight changes
- Maximum weight change per cycle (bounded step size)
- Human approval gate for structural changes (adding/removing edges)
- Holdout regime validation (don't learn exclusively from the most recent regime)

See `RECURSIVE_LEARNING.md` for full specification.

**Recursive learner does not modify layer estimator logic.** It adjusts graph weights, calibration factors, and regime weights only. Layer code changes require human implementation.

### 3.9 Persistence Layer

See `DATABASE_SCHEMA.md`. Supports time-series, graph, event-sourced forecast lifecycle, and audit trail.

---

## 4. Data Flow

### 4.1 Observation Cycle (Continuous)

```
Raw Data → Normalize → Quality Check → Layer Observation → Store
                                                      ↓
                                              Trigger State Update
                                                      ↓
                                              Daily Snapshot Composer
```

### 4.2 Snapshot Cycle (Daily)

```
Layer States (all 6) → Regime Classifier → Interaction Graph (current)
        → System Snapshot Composer → Persist system_snapshots
```

### 4.3 Forecast Cycle (Scheduled — Phase 4+, gated)

```
Layer States → Interaction Graph → Forecast Composer → Store Forecast
                                                    ↓
                                            Schedule Outcome Tracking
```

### 4.4 Learning Cycle (After Outcome)

```
Outcome Recorded → Post-Mortem → System Loop Score (state transitions)
                              → Output Loop Score (forecasts)
                              → Recursive Learner → Propose Adjustments
                              → Human Review (structural) / Auto-Apply (calibration, weights)
```

---

## 5. Regime Framework

Layer importance is **regime-conditional**. V1 defines **five coarse regimes** (refinable, not reducible):

| # | Regime | Characteristics | Expected Dominant Layers |
|---|--------|----------------|--------------------------|
| 1 | `liquidity_expansion` | Falling rates, expanding balance sheets, risk-on | L1, L3 |
| 2 | `liquidity_contraction` | Rising rates, QT, tightening | L1, L2, L4 |
| 3 | `growth_expansion` | Rising GDP, employment, earnings growth | L2, L4, L5 |
| 4 | `growth_contraction` | Recession, earnings decline, credit stress | L1, L2, L4 |
| 5 | `dislocation` | Correlations break, vol spike, policy shock | L3, L6 (short-term); L1 (medium-term) |

All documents, edge criteria, scoring matrices, and `regime_weights` seed data use this **five-regime taxonomy**. `dislocation` is rare; regime-conditional metrics require minimum sample thresholds before conclusions (see SCORING_FRAMEWORK.md).

**Weakness:** Regime classification is itself a model with error. Misclassified regime → misweighted layers. The system must track regime classification accuracy as a meta-metric.

---

## 6. Technology Stack (Proposed, Phase 2+)

Not binding in Phase 1. Recommendations for discussion:

| Concern | Recommendation | Rationale |
|---------|---------------|-----------|
| Language | Python 3.12+ | Ecosystem for data science, research velocity |
| Database | PostgreSQL + TimescaleDB | Relational integrity + time-series |
| Graph storage | PostgreSQL (adjacency) or Neo4j | Interaction graph queries |
| Queue | Redis or PostgreSQL LISTEN/NOTIFY | Simplicity over scale in V1 |
| API | FastAPI | Layer state inspection, forecast retrieval |
| Orchestration | Cron → Prefect (Phase 4+) | Start simple |
| ML (later) | scikit-learn, statsmodels | Interpretable models first; deep learning only with attribution hooks |

---

## 7. Security & Data Governance

- API keys in environment variables, never in repo
- Audit log for all weight changes and hypothesis modifications
- Data license compliance per source (see `DATA_SOURCES.md`)
- No PII expected; market and macro data only

---

## 8. Critical Assumptions & Weaknesses

### 8.1 Assumptions We Are Making

| # | Assumption | Risk if Wrong |
|---|-----------|---------------|
| A1 | Six layers are a useful decomposition | Too coarse or too fine; wrong boundaries |
| A2 | Layer state can be represented in a common schema | Forced homogenization loses discipline-specific nuance |
| A3 | Interactions can be parameterized as weighted edges | Nonlinear, threshold-driven dynamics missed |
| A4 | Post-mortem attribution is possible | Fundamental attribution problem in complex systems |
| A5 | Historical relationships inform future ones | Regime breaks invalidate history |
| A6 | More data improves the model | Conflicting signals increase; signal-to-noise may decrease |
| A7 | Recursive learning converges | May oscillate or overfit to recent regime |

### 8.2 Structural Weaknesses

**1. The Linearity Trap**

The hypothesized L1→L2→...→L6 chain implies sequential causation. Reality includes:

- **Feedback:** L6 (price crash) → L3 (panic) → L1 (policy response)
- **Simultaneity:** L2 and L4 co-move in expansion
- **Omission:** Geopolitics, supply shocks, and technology cycles don't map cleanly to any layer

*Mitigation:* Interaction graph with explicit feedback edges. "Geopolitical shock" as exogenous event layer (Phase 5+).

**2. Frequency Mismatch**

| Layer | Typical Frequency | Latency |
|-------|------------------|---------|
| L1 | Daily–monthly | Hours to days |
| L2 | Weekly–quarterly | Days to weeks (revisions!) |
| L3 | Daily–weekly | Real-time to days |
| L4 | Quarterly | Weeks (reporting lag) |
| L5 | Daily | Minutes to days |
| L6 | Tick–daily | Real-time |

Aligning these into a single "current state" snapshot requires **staleness tolerance** per layer. A quarterly L4 state may be 60 days old while L6 is 60 seconds old. The model must represent and propagate this asymmetry.

**3. The Attribution Problem**

When the composite forecast is wrong, decomposing blame across layers is ill-posed. Layers are correlated; a "wrong" Layer 3 may reflect a "right" Layer 1 that was overweighted.

*Mitigation:* Shapley-value-style attribution in Phase 4+. Accept approximate attribution in V1–V3.

**4. Goodhart's Law**

Once layer scores are gamed (manually or algorithmically) to maximize composite accuracy, they cease to measure what they were designed to measure.

*Mitigation:* Separate **calibration scores** (are you honest about confidence?) from **accuracy scores** (were you right?).

**5. Human Discipline Contamination**

Each layer encodes a field's priors. If Layer 2 is built by macro economists' consensus, it may lag rather than lead. The model may converge to "what everyone already thinks."

*Mitigation:* Track **surprise value** — layers that disagree with consensus and are right get higher future weight.

**6. Recursive Overfitting**

With enough post-mortems, the system can fit noise in interaction weights. Recent regime dominates; out-of-sample degradation follows.

*Mitigation:* Walk-forward validation, weight change bounds, minimum evidence thresholds. See `RECURSIVE_LEARNING.md`.

### 8.3 Missing Pieces (Acknowledged Gaps)

| Gap | Priority | Notes |
|-----|----------|-------|
| Exogenous shock layer (geopolitics, pandemics) | High | No clean home in L1–L6 |
| Cross-asset contagion | High | Model is per-instrument or per-index? |
| Market microstructure | Medium | Subsumed in L6 but may deserve separation |
| Fiscal policy (non-CB) | Medium | Partially in L1, partially in L2 |
| Crypto / DeFi as parallel credit system | Low (V1) | May challenge L1 definition |
| Liquidity provision / market making | Medium | Affects L6 but originates outside |
| Demographics | Low | Slow-moving L2 input, ignored in V1 |
| Climate / energy transition | Low | Structural L2/L4 shift |

---

## 9. Success Criteria for V1 Architecture

The architecture is successful if:

1. **A researcher can inspect** today's `SystemSnapshot` via `umsm snapshot` without generating a forecast
2. **A researcher can trace** any composite forecast back to a snapshot, layer states, interaction weights, and observations
3. **A post-mortem can score** system-loop state transitions independently of price outcomes
4. **The interaction graph can change** without redeploying layer modules
5. **A new data source can be added** to one layer without affecting others (enforced by `series_layer_map`)
6. **The hypothesis hierarchy can be versioned** and A/B tested against alternative structures
7. **L5 stub is replaceable** by real L5 state without schema migration

---

## 10. What V1 Architecture Explicitly Excludes

- Trade execution or order management
- Real-time signal streaming
- Automated position sizing
- Portfolio optimization
- Alternative data ML pipelines without attribution
- TradingView or charting platform integration
- Any form of browser automation for market data

---

## 11. Open Architecture Decisions (For Phase 2)

| Decision | Options | Recommendation |
|----------|---------|----------------|
| Granularity | Per-index (SPX) vs per-asset vs global | Start with 3–5 indices + 1 global regime |
| Forecast horizon | Fixed (e.g., 1M, 3M) vs adaptive | Fixed horizons in V1 (1W, 1M, 3M) |
| Layer coupling | Tight (shared state object) vs loose (message passing) | Loose — message passing with schema validation |
| Consensus vs independent layers | Pooled vs independent | Independent with dissent tracking |
| Human UI | CLI vs web dashboard | CLI: `umsm snapshot` default; Jupyter for state visualization; dashboard Phase 4 |
