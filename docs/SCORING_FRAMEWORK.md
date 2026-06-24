# Scoring Framework — UMSM V1

**Purpose:** Define how layer states, state transitions, layer forecasts, interaction predictions, and derived output forecasts are scored.

---

## Dual Scoring Tracks

| Track | Loop | Primary metric | Drives learning |
|-------|------|----------------|-----------------|
| **System track** | System loop | **State-transition accuracy** | Yes (primary) |
| **Output track** | Output loop | Forecast calibration + directional accuracy | Yes (secondary) |

System-track scores must be computable **without reference to SPX price direction**.

---

## Scoring Philosophy

1. **Score state transitions before output forecasts** — if the system loop fails, output accuracy is suspect
2. **Score layers independently before scoring the composite** — domain accuracy ≠ causal contribution
3. **Calibration before accuracy** — honest probabilities over confident guesses
4. **Separate directional from magnitude** — partial success is valid
5. **Regime-conditional scoring** — five regimes; `dislocation` exempt below N=20
6. **Dissent is scored** — penalize overconfident forecasts when layers disagree
7. **Attribution is heuristic until Shapley** — label `best_layer`/`worst_layer` as rank, not causation

---

## Score Types

| Score Type | What It Measures | Applied To | Track |
|------------|-----------------|------------|-------|
| **State-transition** | Did predicted layer phase/field transition occur within lag window? | Interaction edges, system loop | System |
| **Transition timing** | Did transition occur within expected lag bounds? | Interaction edges | System |
| **Directional** | Was the predicted direction correct? | Layer/output forecasts | Output |
| **Magnitude** | How close was the predicted move to realized? | Layer/output forecasts | Output |
| **Calibration** | Do stated probabilities match outcomes? | Probabilistic forecasts | Output |
| **Consistency** | Did cross-layer state predictions cohere? | Interaction graph | System |
| **Dissent** | Was disagreement predictive of error? | Composite/output | Output |
| **Surprise** | Did layer disagree with consensus and win? | Per-layer (when consensus data exists) | Output |

---

## System Loop: State-Transition Scoring (Primary)

### Definition

For each interaction edge (source → target) at forecast time, the system predicts a **target layer state transition**:

```
StateTransitionPrediction:
  edge_id: string
  source_field: string          # e.g., L1.credit_cycle_phase
  target_field: string          # e.g., L2.growth_phase
  predicted_transition: string  # e.g., late_cycle → contraction
  lag_min_days: int
  lag_max_days: int
  confidence: float
```

At outcome time (within `[lag_min, lag_max]` after prediction):

```
transition_hit = 1.0  if target_field transitioned as predicted
transition_hit = 0.5  if target_field moved directionally but not exact enum
transition_hit = 0.0  if target_field did not change as predicted
transition_hit = null if lag window not yet elapsed
```

### Edge System Score

```
edge_system_score = mean(transition_hit) over valid predictions for edge
timing_score = 1.0 if realized transition date within [lag_min, lag_max], else decaying penalty
```

### System Loop Composite

```
system_loop_score = weighted_mean(edge_system_score × edge.weight_confidence)
```

**Target (V1):** system_loop_score > 0.55 on ≥ 10 active edges with N ≥ 30 predictions each before enabling aggressive weight learning.

### What State-Transition Scoring Is Not

- Not SPX direction
- Not correlation of layer floats
- Not "layer was right about price"

---

## Layer-Level Scoring

### Directional Score

For a layer forecasting direction of its primary target variable:

```
directional_score = 1.0  if sign(forecast) == sign(realized)
directional_score = 0.0  if sign(forecast) != sign(realized)
directional_score = 0.5  if realized move < noise_threshold (no meaningful move)
```

**Noise threshold:** 0.5 × rolling 20-day realized volatility of the target. Moves within this band are "flat" — neither direction scores a full win or loss.

### Magnitude Score

For layers producing level or range forecasts:

```
magnitude_error = |forecast_midpoint - realized| / realized_volatility
magnitude_score = max(0, 1 - magnitude_error)
```

Capped at [0, 1]. A forecast within 1 standard deviation of realized scores ≥ 0.

### Calibration Score (Brier)

For probabilistic forecasts (e.g., "60% probability of risk-off"):

```
brier_score = (probability_stated - outcome_binary)²

where outcome_binary = 1 if event occurred, 0 if not
```

**Lower is better.** Track rolling Brier score over last N forecasts.

**Calibration bins:** Group forecasts by stated probability (0–10%, 10–20%, ..., 90–100%). In each bin, actual frequency should match stated probability. Deviation = miscalibration.

```
calibration_error = Σ |actual_frequency_bin - midpoint_bin| / num_bins
```

### Confidence-Weighted Score

Layers state confidence. Score whether confidence was appropriate:

```
confidence_score:
  if correct and high_confidence → 1.0
  if correct and low_confidence  → 0.7 (right but uncommitted)
  if wrong and high_confidence   → 0.0 (dangerous overconfidence)
  if wrong and low_confidence    → 0.3 (wrong but appropriately uncertain)
```

This penalizes overconfident wrong forecasts more than humble wrong forecasts.

### Layer Composite Score

Each layer receives a single composite score per forecast cycle:

```
layer_composite = w_dir × directional_score
                + w_mag × magnitude_score
                + w_cal × (1 - brier_score)
                + w_conf × confidence_score
                + w_surp × surprise_bonus
```

**Default weights (V1):**

| Component | Weight | Rationale |
|-----------|--------|-----------|
| Directional | 0.35 | Most important for downstream use |
| Magnitude | 0.15 | Secondary; hard to get right |
| Calibration | 0.25 | Critical for trust |
| Confidence | 0.15 | Penalize overconfidence |
| Surprise | 0.10 | Reward independent thinking |

Weights are configurable per layer (L6 may weight magnitude higher; L2 may weight calibration higher).

---

## Per-Layer Scoring Targets

Each layer is scored against its **natural target variable**, not price (except L6):

| Layer | Scoring Target | Horizon |
|-------|---------------|---------|
| L1 | Change in HY OAS or NFCI | 1M, 3M |
| L2 | Change in GDP nowcast or CPI print | 1M, 3M |
| L3 | Change in AAII bull-bear spread or COT positioning | 1M |
| L4 | Earnings revision direction or EPS surprise | 1M, 3M |
| L5 | Cross-layer coherence direction or leading-layer transition | 1M |
| L6 | Price direction and magnitude | 1W, 1M, 3M |

**Why not score everything against price?** Because it would collapse the model into "did price go up" — exactly what we're trying to avoid. Each layer must demonstrate value in its own domain.

---

## Interaction Scoring

### System Track (Primary)

Interaction edges are scored on **state-transition accuracy** (see System Loop above). Edge weight learning is driven by `edge_system_score`, not by SPX outcomes.

### Output Track (Secondary)

For consistency checks at output-forecast time only:

### Consistency Score (System Track)

When multiple layers predict compatible **state transitions** (not SPX direction):

```
consistency_score:
  agreement_ratio = compatible_transition_predictions / total_edge_predictions
```

### Dissent Score (System Track)

```
dissent_score = 1 - agreement_ratio
```

Applied to state-transition predictions. High system dissent = fragmented subsystem states.

---

## Output Loop: Derived Forecast Scoring (Secondary)

Composite and layer output forecasts (price, credit, etc.) are scored on the output track. **Output scores do not drive interaction weight learning directly** — they inform calibration and regime output weights only.

### Primary Metrics

| Metric | Formula | Target (V1) |
|--------|---------|-------------|
| Directional accuracy | % correct direction at horizon | > 55% (exploratory until N > 200) |
| Brier score | Mean squared probability error | Beat persistence baseline |
| Hit rate by confidence decile | Accuracy in each confidence bin | Monotonically increasing |

**Removed:** Sharpe of forecast returns (strategy-like; incompatible with non-trading framing).

### Dissent Score (Output Track)

```
dissent_penalty:
  if dissent_score > 0.5 AND output_wrong → additional penalty
  if dissent_score > 0.5 AND output_right → dissent was noise (no penalty)
  if dissent_score < 0.2 AND output_wrong → strong penalty (overconfidence)
```

### Output Composite Score

```
output_composite_score = w_dir × directional_score
                       + w_cal × (1 - brier_score)
                       + w_dissent × dissent_adjustment
```

Directional weight reduced vs prior version; calibration weighted equally.

**Default weights:**

| Component | Weight |
|-----------|--------|
| Directional | 0.25 |
| Calibration | 0.35 |
| Dissent adjustment | 0.20 |
| Layer domain accuracy (output) | 0.20 |

---

## Regime-Conditional Scoring

All scores are computed **globally and per-regime**:

```
score_global = mean(scores across all cycles)
score_regime_r = mean(scores where regime == r)
```

### Regime Performance Matrix

Track a matrix of layer × regime × score_type:

| Layer | `liquidity_expansion` | `liquidity_contraction` | `growth_expansion` | `growth_contraction` | `dislocation` |
|-------|----------------------|------------------------|-------------------|---------------------|---------------|
| L1 | ? | ? | ? | ? | ? |
| L2 | ? | ? | ? | ? | ? |
| L3 | ? | ? | ? | ? | ? |
| L4 | ? | ? | ? | ? | ? |
| L5 | ? | ? | ? | ? | ? |
| L6 | ? | ? | ? | ? | ? |

This matrix drives recursive learning: layers that consistently score well in a regime receive higher weight in that regime.

---

## Post-Mortem Scoring Template

Each completed forecast cycle produces a structured post-mortem:

```
PostMortem:
  forecast_id: uuid
  forecast_date: datetime
  horizon: duration
  target: string
  
  # What we predicted
  composite_forecast: CompositeForecast
  layer_forecasts: LayerForecast[]
  interaction_predictions: InteractionPrediction[]
  regime_at_forecast: RegimeContext
  dissent_score_at_forecast: float
  
  # What happened
  realized_outcome: Outcome
  regime_at_outcome: RegimeContext
  regime_changed: bool
  
  # Scores
  layer_scores: LayerScore[] (per layer)
  interaction_scores: InteractionScore[]
  composite_score: CompositeScore
  
  # Attribution (heuristic — not causal)
  best_layer: layer_id (highest layer_domain_score; label as heuristic_rank)
  worst_layer: layer_id (lowest layer_domain_score; label as heuristic_rank)
  most_predictive_interaction: edge_id
  least_predictive_interaction: edge_id
  
  # Narrative
  summary: string (template-generated)
  key_lesson: string
  recommended_adjustments: Adjustment[]
```

---

## Scoring Cadence

| Event | Scoring Action |
|-------|---------------|
| Forecast created | Record predictions; no scoring yet |
| Horizon reached | Outcome tracker records realized values |
| Outcome recorded | Scoring engine computes all scores |
| Scores computed | Post-mortem generated |
| Post-mortem complete | Recursive learner receives input |
| Monthly | Aggregate score report across all cycles |
| Quarterly | Regime-conditional performance review |

---

## Baseline Comparisons

UMSM scores are meaningless without baselines:

| Baseline | Description | Purpose |
|----------|-------------|---------|
| **Persistence (system state)** | Layer phases unchanged | System-loop baseline |
| **Random** | 50% directional, uniform probabilities | Output floor |
| **Single best layer** | Output = highest domain-scoring layer | Is integration valuable? |
| **L6 only** | Output = technical forecast only | Is multi-layer valuable? |

**UMSM must beat system-state persistence on state-transition scoring to justify graph learning.** Output track must beat random on calibration.

---

## Scoring Weaknesses & Mitigations

| Weakness | Mitigation |
|----------|------------|
| Small sample sizes per regime | Report confidence intervals on scores; minimum N=20 per regime before drawing conclusions |
| Multiple testing (6 layers × 5 regimes × 3 horizons) | Pre-register primary metrics; treat others as exploratory |
| Score gaming (optimizing metrics without improving understanding) | Separate calibration from accuracy; human review of post-mortems |
| Non-stationary baselines | Recompute baselines on rolling windows |
| Layer scores correlated (all wrong together in crashes) | Track conditional independence of layer errors |
| Horizon overlap (1W and 1M forecasts on same date) | Score independently; note correlation in reports |

---

## Score Storage & Reporting

All scores persist to database (see `DATABASE_SCHEMA.md`, `forecast_scores` table).

### Monthly Report Contents

1. Global composite score trend
2. Per-layer score trend
3. Regime-conditional breakdown
4. Top 3 best and worst post-mortems (narrative)
5. Interaction edge performance ranking
6. Calibration plot (stated vs actual probabilities)
7. Dissent analysis (does disagreement predict error?)
8. Comparison to baselines

---

## Model Validation Gates (Replaces Edge-First Framing)

Phase 6 evaluates **system model validity** first, trading edge second:

| Gate | Criterion |
|------|-----------|
| G1 | system_loop_score > 0.55 on ≥ 10 edges (N ≥ 30 each) |
| G2 | ≥ 3 layer domain forecasts beat persistence |
| G3 | Learned edge weights stable (|Δ| < 0.02 over 50 cycles) |
| G4 | Redundancy: ≤ 2 layer pairs with correlation > 0.85 unexplained |
| G5 | Output calibration beats persistence (secondary) |
| G6 | High-dissent output forecasts have lower accuracy (self-awareness) |

Trading edge evaluation is **Phase 7 downstream** — not Phase 6 success definition.
