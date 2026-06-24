# Model Intelligence Metrics — UMSM V1

**Purpose:** Define how we measure whether **the market model itself** is learning and improving over time.

**Scope:** Model intelligence only. Not trading performance.

**Explicitly excluded from this document:**
- Profit, P&L, returns attribution
- Win rate, hit rate on tradable signals
- SPY/SPX direction or any equity index direction as a primary metric
- Trade outcomes, execution quality, slippage, position sizing

Those belong to Phase 7 downstream — if ever. They cannot validate whether the **system model** understands the market.

---

## 1. What “Model Learning” Means Here

The model is learning if, over successive learning cycles:

1. It **understands subsystem state** more faithfully (snapshots are complete, coherent, honestly uncertain)
2. Its **probabilistic claims calibrate** (stated confidence matches frequency of outcomes)
3. It **discovers and stabilizes relationships** between layers (interaction graph improves structurally)
4. Its **interaction predictions** about state transitions become more accurate
5. Its **layers** provide independent, domain-valid intelligence — not redundant price proxies

Learning is evidenced by **trend improvement on model-native metrics**, not by a single good quarter for index direction.

---

## 2. Measurement Architecture

### 2.1 Two Tracks (Inherited from v1.1)

| Track | Question | Primary metrics |
|-------|----------|----------------|
| **System track** | Does the model understand how subsystems interact? | State-transition accuracy, timing, coherence |
| **Output track** | Are probabilistic domain forecasts honest? | Calibration error, Brier (domain targets only) |

**Rule:** System-track metrics determine whether the model is learning **structure**. Output-track metrics determine whether the model is learning **honesty**. Neither track uses index price direction.

### 2.2 Time Windows

All intelligence metrics are computed on rolling windows:

| Window | Use |
|--------|-----|
| **W30** | Early alert (noisy) |
| **W90** | Primary trend detection |
| **W200** | Validation / gate decisions |

Improvement requires W90_current **>** W90_prior on primary metrics, with W200 confirmation before structural changes are approved.

### 2.3 Baselines (Required)

No metric is interpreted in isolation. Every metric is reported **vs baseline**:

| Baseline | Definition |
|----------|------------|
| **Persistence** | Target subsystem state/phase does not change |
| **Random transition** | Uniform random phase among valid enums |
| **Seed graph** | Initial hypothesis matrix weights (frozen reference) |
| **Equal-weight layers** | No regime or edge learning applied |

The model is not learning if it only beats random but not persistence on system-track metrics.

---

## 3. Pillar A — System Understanding

*Does the model represent the market system faithfully at each snapshot?*

These metrics evaluate **SystemSnapshot** quality and internal coherence — not forecasts.

### A1. Snapshot Completeness (`snapshot_completeness`)

```
snapshot_completeness = layers_with_valid_state / 6
```

A layer has valid state if: `confidence > 0`, `staleness_hours` within invalid threshold, and state is not placeholder (L5 stub excluded from penalty in Phase 2).

| Threshold | Interpretation |
|-----------|----------------|
| < 0.83 (5/6) | Warning — incomplete system view |
| ≥ 0.83 | Acceptable |
| = 1.0 (Phase 3+, L5 active) | Full system |

**Trend:** W90 mean increasing → model ingesting/estimating more reliably.

---

### A2. Cross-Layer Coherence (`cross_layer_coherence`)

From L5 when active; from snapshot `dissent_map` when L5 is stub:

```
cross_layer_coherence = 1 - normalized_dissent_magnitude
```

where `dissent_magnitude` = weighted disagreement across layer phase enums on a compatible scale.

| Threshold | Interpretation |
|-----------|----------------|
| < 0.40 sustained | Fragmented system — high internal conflict |
| 0.40 – 0.70 | Normal disagreement |
| > 0.70 | Suspicious agreement — check redundancy (A4) |

**Not a goal to maximize blindly.** Coherence should rise when subsystems align, fall when they should disagree.

---

### A3. Staleness Honesty (`staleness_honesty`)

Measures whether confidence **decreases** as staleness increases (honest uncertainty):

```
staleness_honesty = corr(-staleness_hours, confidence) across layer-days
```

Target: **negative correlation** (more stale → lower confidence).

| Value | Interpretation |
|-------|----------------|
| ≥ 0.0 | Model overconfident on stale data — failing |
| < -0.30 | Acceptable honesty |
| < -0.50 | Strong honesty |

---

### A4. Layer Independence (`layer_independence`)

```
layer_independence = 1 - mean(|ρ_ij|) for i≠j
```

where `ρ_ij` = correlation of layer state feature vectors over W90.

| Threshold | Interpretation |
|-----------|----------------|
| < 0.15 | Layers redundant — not six observatories |
| 0.15 – 0.50 | Acceptable partial overlap |
| > 0.50 | False diversity — scanner collapse risk |

**Trend:** Stable or slowly rising independence as L5 activates and layers specialize → learning.

**Pair flag:** Any pair with |ρ| > 0.85 unexplained → blocks forecast gate (per RESEARCH_ROADMAP).

---

### A5. Regime Discrimination (`regime_discrimination`)

When N ≥ 20 per regime bucket:

```
regime_discrimination = between_regime_variance / total_variance
```

computed on layer state vectors across W200. Measures whether the regime classifier separates meaningfully different system states.

| Threshold | Interpretation |
|-----------|----------------|
| < 0.10 | Regime taxonomy not informative |
| ≥ 0.20 | Regimes distinguish system states |
| `dislocation` exempt if N < 20 | Sparse regime — exclude from gate |

---

### System Understanding Composite (`system_understanding_score`)

```
SUS = 0.25 × snapshot_completeness
    + 0.25 × cross_layer_coherence_norm
    + 0.20 × staleness_honesty_norm
    + 0.20 × layer_independence
    + 0.10 × regime_discrimination
```

Normalized to [0, 1]. Report vs W90_prior; improvement if Δ ≥ +0.03.

---

## 4. Pillar B — Forecast Calibration

*Are the model's probabilistic claims honest about uncertainty?*

Applies to **domain forecasts** (credit spread trajectory, macro phase probability, sentiment mean-reversion, earnings revision, cross-layer coherence, technical structure persistence) — **not** index price direction.

### B1. Brier Score (`brier_domain`)

Per layer domain target:

```
brier = mean((p_stated - outcome_binary)²)
```

Lower is better. Tracked per layer and aggregated.

**Improvement:** W90 Brier < W90_prior AND brier < persistence_brier.

---

### B2. Calibration Error (`calibration_error`)

Per layer, bin stated probabilities into deciles:

```
calibration_error = mean(|actual_frequency_bin - bin_midpoint|)
```

| Threshold | Interpretation |
|-----------|----------------|
| > 0.15 | Poorly calibrated |
| 0.08 – 0.15 | Acceptable |
| < 0.08 | Well calibrated |

**Trend:** W90 calibration_error decreasing → model learning honesty.

---

### B3. Confidence Reliability (`confidence_reliability`)

```
confidence_reliability = corr(stated_confidence, domain_outcome_hit)
```

over W90. Target: **positive correlation** — higher stated confidence associates with higher domain hit rate.

| Value | Interpretation |
|-------|----------------|
| < 0.10 | Confidence scores are noise |
| ≥ 0.25 | Confidence is informative |
| ≥ 0.40 | Strong reliability |

---

### B4. Overconfidence Penalty Rate (`overconfidence_rate`)

```
overconfidence_rate = count(wrong AND confidence > 0.75) / count(confidence > 0.75)
```

**Trend:** Decreasing over W90 → calibration learning working.

---

### Calibration Composite (`calibration_score`)

```
CS = 0.35 × (1 - brier_norm)
   + 0.35 × (1 - calibration_error_norm)
   + 0.20 × confidence_reliability_norm
   + 0.10 × (1 - overconfidence_rate)
```

**Model calibration is improving** if CS_W90 increases ≥ +0.02 vs prior window.

---

## 5. Pillar C — Relationship Discovery

*Is the model discovering how layers connect — beyond the seed hypothesis?*

### C1. Edge Weight Convergence (`edge_convergence`)

For each active edge:

```
edge_stability = 1 - mean(|Δweight|) over last 10 learning cycles
```

Aggregate:

```
edge_convergence = mean(edge_stability) across active edges
```

| Threshold | Interpretation |
|-----------|----------------|
| < 0.70 | Weights still oscillating — not converged |
| ≥ 0.85 | Stable learned structure |
| = 1.0 | Frozen (may indicate learning plateau) |

**Learning signal:** Convergence rising from 0.70 → 0.85 while C2 improves = healthy discovery.

---

### C2. Learned vs Seed Divergence (`learned_seed_divergence`)

```
learned_seed_divergence = mean(|w_learned - w_seed|) across edges
```

| Range | Interpretation |
|-------|----------------|
| < 0.05 | Model agrees with seed — no discovery yet (normal early) |
| 0.05 – 0.20 | Meaningful divergence — relationships being tested |
| > 0.30 | Major structural shift — requires human review |

**Combined with C3:** Divergence without accuracy gain = overfitting.

---

### C3. Graph Predictive Lift (`graph_predictive_lift`)

```
graph_predictive_lift = system_loop_score_learned - system_loop_score_seed
```

Positive lift on W200 with walk-forward validation → graph learning adds intelligence.

---

### C4. Structural Proposal Quality (`structural_proposal_hit_rate`)

For human-reviewed structural changes (add/remove edge, hypothesis switch):

```
structural_proposal_hit_rate = proposals_that_improved_W90_system_loop / total_approved
```

Tracked after 5+ proposals. Low rate → stop auto-proposing structure.

---

### C5. Hypothesis A/B Separation (`hypothesis_separation`)

When shadow hypotheses run:

```
hypothesis_separation = |system_loop_score_active - system_loop_score_shadow|
```

Sustained separation > 0.05 on W200 → evidence for/against active hypothesis.

---

### Relationship Discovery Composite (`relationship_discovery_score`)

```
RDS = 0.30 × edge_convergence
    + 0.25 × graph_predictive_lift_norm
    + 0.20 × learned_seed_divergence_norm  (capped — too high penalized)
    + 0.15 × structural_proposal_hit_rate
    + 0.10 × hypothesis_separation_norm
```

**Discovery without lift** (high divergence, negative C3) triggers overfitting alert.

---

## 6. Pillar D — Interaction Accuracy

*Are cross-layer state-transition predictions correct?*

Primary system-loop intelligence metric. Defined fully in SCORING_FRAMEWORK.md; summarized here.

### D1. State-Transition Hit Rate (`transition_hit_rate`)

Per edge:

```
transition_hit_rate = mean(transition_hit) over W90
```

where `transition_hit` ∈ {0.0, 0.5, 1.0}.

| Threshold | Interpretation |
|-----------|----------------|
| ≤ 0.50 | No better than coin flip on transitions |
| 0.50 – 0.55 | Marginal |
| > 0.55 | Model understands this interaction (N ≥ 30 required) |
| > 0.65 | Strong (verify not overfit) |

---

### D2. Transition Timing Accuracy (`transition_timing`)

```
transition_timing = mean(timing_score) over W90
```

Measures whether transitions occur within predicted lag bounds `[lag_min, lag_max]`.

---

### D3. System Loop Score (`system_loop_score`)

```
system_loop_score = weighted_mean(transition_hit_rate × weight_confidence)
```

**Primary gate (G1):** `system_loop_score > 0.55` on ≥ 10 edges, N ≥ 30 each (W200).

---

### D4. Interaction Consistency (`interaction_consistency`)

```
interaction_consistency = compatible_transition_predictions / total_edge_predictions
```

High consistency + low hit rate = model is confidently wrong about structure. Penalize.

---

### D5. Regime-Conditional Interaction Accuracy (`regime_interaction_accuracy`)

Per regime (5 regimes; `dislocation` exempt if N < 20):

```
regime_interaction_accuracy[r] = system_loop_score within regime r
```

**Gate (G7):** Positive in ≥ 4 of 5 regimes.

---

### Interaction Accuracy Composite (`interaction_accuracy_score`)

```
IAS = 0.45 × system_loop_score
    + 0.25 × transition_timing
    + 0.20 × interaction_consistency_norm
    + 0.10 × regime_interaction_accuracy_mean
```

**Model interaction intelligence is improving** if IAS_W90 ≥ IAS_W90_prior + 0.02 for two consecutive cycles.

---

## 7. Pillar E — Layer Intelligence

*Does each layer provide valid, independent domain knowledge?*

Layer intelligence ≠ causal contribution to price. It = **domain subsystem forecasting quality**.

### E1. Domain Hit Rate (`domain_hit_rate`)

Per layer, on its **native target** (see SCORING_FRAMEWORK.md):

| Layer | Domain target (examples) |
|-------|---------------------------|
| L1 | HY OAS direction, NFCI trajectory |
| L2 | GDP nowcast direction, CPI regime shift |
| L3 | AAII spread change, COT positioning shift |
| L4 | Earnings revision direction, margin trend |
| L5 | Cross-layer coherence direction, leading-layer transition |
| L6 | Market structure persistence (trend/range), not index P&L |

```
domain_hit_rate[layer] = mean(directional_score) over W90
```

**Gate (G2):** ≥ 3 layers with `domain_hit_rate > 0.52` vs persistence (N ≥ 50).

---

### E2. Domain Calibration (`domain_calibration`)

Per-layer Brier and calibration_error on domain events only.

**Trend:** Decreasing calibration_error per layer over W90.

---

### E3. Independent Information (`independent_information`)

Partial correlation of layer domain outcome residual with all other layers' domain outcomes:

```
independent_information[layer] = 1 - mean(|partial_corr_layer_others|)
```

**Trend:** Rising independent_information → layers contributing unique intelligence.

---

### E4. State Estimation Stability (`state_stability`)

```
state_stability[layer] = 1 - (phase_flips / total_days)
```

over W30, where `phase_flip` = primary enum changes without corresponding observation update.

| Threshold | Interpretation |
|-----------|----------------|
| < 0.70 | Noisy state estimator — threshold churn |
| ≥ 0.85 | Stable state representation |

---

### E5. Layer Confidence Integrity (`layer_confidence_integrity`)

Per layer: B4 overconfidence_rate applied at layer scope.

---

### Layer Intelligence Composite (`layer_intelligence_score`)

```
LIS = mean_over_layers(
    0.35 × domain_hit_rate
  + 0.30 × (1 - domain_calibration_error_norm)
  + 0.20 × independent_information
  + 0.15 × state_stability
)
```

Report per-layer and aggregate. **Improving** if LIS_W90 > LIS_W90_prior + 0.02.

---

## 8. Model Intelligence Index (MII)

Single rolling index for executive trend monitoring:

```
MII = 0.30 × IAS      (interaction accuracy — system loop)
    + 0.25 × LIS      (layer intelligence)
    + 0.20 × RDS      (relationship discovery)
    + 0.15 × CS       (calibration)
    + 0.10 × SUS      (system understanding)
```

| MII (W90) | Interpretation |
|-----------|----------------|
| < 0.45 | Model not learning — investigate fundamentals |
| 0.45 – 0.55 | Early / adolescent — collecting evidence |
| 0.55 – 0.65 | Mature intelligence — structure validating |
| > 0.65 | Strong — verify not overfit (walk-forward) |

### 8.1 Model Is Learning (Formal Definition)

The model **is learning** over interval `[t-90, t]` if **all** of the following hold:

| # | Criterion |
|---|-----------|
| L1 | `MII_W90(t) > MII_W90(t-90)` by ≥ 0.02 |
| L2 | `system_loop_score` improving OR stable above 0.55 |
| L3 | `calibration_error` decreasing on ≥ 3 layers |
| L4 | `edge_convergence` ≥ 0.80 OR still in adolescent phase (cycles < 100) |
| L5 | `graph_predictive_lift` > 0 on W200 walk-forward |
| L6 | No overfitting flags active (Section 9) |

If L1 fails but L2–L3 pass → **structural learning without integration** (graph may be wrong).

If L3 fails but L1 passes → **lucky domain hits without honesty** — do not trust forecasts.

---

## 9. False Learning Detection

Metrics that catch optimization on noise:

| Flag | Condition | Response |
|------|-----------|----------|
| **F1: Weight oscillation** | Same edge Δweight sign flips ≥ 3 in 10 cycles | Freeze edge |
| **F2: Divergence without lift** | `learned_seed_divergence > 0.25` AND `graph_predictive_lift ≤ 0` | Rollback weights |
| **F3: Train/validation gap** | W90 train system_loop_score − W90 holdout > 0.10 | Halt learning |
| **F4: Redundancy collapse** | `layer_independence` < 0.15 for 30 days | Halt forecasts; redesign layers |
| **F5: Coherence without accuracy** | `cross_layer_coherence > 0.80` AND `system_loop_score < 0.50` | Layers echoing — not thinking |
| **F6: Confidence inflation** | `overconfidence_rate` increasing 3 cycles | Reduce calibration factors |
| **F7: Regime lucky** | Regime accuracy positive in < 3 of 5 regimes | Regime weights invalid |

**Model is not learning** if any F1–F3 active, regardless of MII.

---

## 10. Reporting Cadence

| Report | Frequency | Contents |
|--------|-----------|----------|
| **Daily** | After snapshot | `snapshot_completeness`, staleness map, dissent summary |
| **Weekly** | Monday | Per-pillar snapshots, edge leaderboard |
| **Monthly** | 1st | MII trend, W90 vs prior, false-learning flags |
| **Quarterly** | | Full gate evaluation (G1–G7), regime matrix, hypothesis A/B |

### Monthly Model Intelligence Report (Required)

1. MII trend (W30, W90, W200)
2. Five pillar composites with Δ vs prior period
3. Top 5 / bottom 5 edges by `transition_hit_rate`
4. Per-layer domain_hit_rate and independence
5. Active false-learning flags
6. Learned vs seed graph diff visualization
7. Verdict: **Learning / Plateau / Degrading / False learning**

---

## 11. Mapping to Phase Gates

| Gate | Metric source |
|------|---------------|
| G1 | D3 `system_loop_score` |
| G2 | E1 `domain_hit_rate` (≥ 3 layers) |
| G3 | C1 `edge_convergence` |
| G4 | A4 `layer_independence` |
| G5 | B1–B2 calibration vs persistence |
| G6 | B4 dissent on output track |
| G7 | D5 `regime_interaction_accuracy` |

See SCORING_FRAMEWORK.md and RESEARCH_ROADMAP.md Phase 6.

---

## 12. Persistence Schema (Phase 2+)

Store computed metrics for trend analysis:

```
model_intelligence_reports:
  report_id, report_date, window_days
  mii, sus, cs, rds, ias, lis
  system_loop_score, calibration_error_mean
  layer_independence, edge_convergence
  false_learning_flags: jsonb
  verdict: enum [learning, plateau, degrading, false_learning]
```

Computed by batch job after each learning cycle. Raw inputs remain in `system_loop_scores`, `layer_scores`, `system_snapshots`.

---

## 13. What This Document Does Not Claim

- High MII does **not** imply trading edge
- Domain hit rate on L6 structure ≠ profitable timing
- Relationship discovery ≠ causal proof (correlation and lag patterns only)
- Layer intelligence ≠ Shapley attribution (deferred)

Model intelligence metrics answer: **Is our representation of the market system getting better?** Trading answers a different question — deliberately later.

---

## 14. Minimum Data Before Interpretation

| Phase | Minimum cycles | Metrics valid |
|-------|----------------|---------------|
| Phase 2–3 | 0–30 snapshots | A1, A3, A4 only |
| Phase 4 | 30–100 transitions | + D1–D3 (exploratory) |
| Phase 5 | 100–200 | Full MII components |
| Phase 6 | 200+ | Gate evaluation |

Do not declare "the model is learning" before 100 state-transition outcomes.

---

*Companion documents: SCORING_FRAMEWORK.md (formulas), RECURSIVE_LEARNING.md (weight updates), DATABASE_SCHEMA.md (persistence).*
