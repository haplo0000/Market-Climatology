# Recursive Learning Framework — UMSM V1

**Purpose:** Define how the system learns from outcomes via **two coupled loops** — system loop (primary) and output loop (secondary) — without becoming a black box or overfitting to SPX direction.

---

## Dual Learning Loops

| Loop | Primary metric | What changes | Auto-apply? |
|------|---------------|--------------|-------------|
| **System loop** | State-transition accuracy | Interaction edge weights, lag bounds, regime map | Yes (bounded) |
| **Output loop** | Forecast calibration | Output confidence scaling, regime output weights | Yes (bounded) |

**Rule:** Interaction edge weights are updated **only** from system-loop scores. Output-loop scores **never** directly drive edge weight changes.

```
┌──────────────────────────────────────────────────────────────────┐
│                     RECURSIVE INTELLIGENCE LOOP                   │
│                                                                  │
│  1. OBSERVE     Layer states + daily SystemSnapshot              │
│       ↓                                                          │
│  2. PREDICT     State-transition predictions (system)           │
│                 Derived forecasts (output, optional/gated)       │
│       ↓                                                          │
│  3. TRACK       Outcomes at lag windows + forecast horizons      │
│       ↓                                                          │
│  4. SCORE       System track: state-transition hit/miss          │
│                 Output track: calibration, directional           │
│       ↓                                                          │
│  5. POST-MORTEM Decompose system vs output errors                │
│       ↓                                                          │
│  6. LEARN       System loop → edge weights, lags                 │
│                 Output loop → calibration, output weights      │
│       ↓                                                          │
│  7. APPLY       Auto-apply bounded; human-approve structural     │
│       ↓                                                          │
│  8. REPEAT                                                       │
└──────────────────────────────────────────────────────────────────┘
```

---

## Core Loop (Prior Section Superseded)

The single-loop diagram is replaced by the dual-loop model above. See SCORING_FRAMEWORK.md for state-transition metric definition.

---

## Learning Scope

The system learns **three categories** of parameters, with different approval requirements:

| Category | What Changes | Loop | Auto-Apply? | Approval |
|----------|-------------|------|-------------|----------|
| **Interaction weights** | Edge weights in interaction graph | System | ✅ Yes (bounded) | None |
| **Lag bounds** | `lag_min_days`, `lag_max_days` on edges | System | ✅ Yes (bounded) | None |
| **Regime map** | Regime classifier thresholds | System | ❌ No | Human |
| **Calibration** | Layer confidence scaling factors | Output | ✅ Yes (bounded) | None |
| **Regime output weights** | Layer importance for output forecasts per regime | Output | ✅ Yes (bounded) | None |
| **Structural** | Add/remove edges, reorder hierarchy | System | ❌ No | Human required |
| **Layer logic** | State estimator rules/thresholds | — | ❌ No | Human required |
| **Hypothesis** | Active hierarchy version | System | ❌ No | Human required |

---

## Learning Inputs

Each learning cycle receives:

```
LearningInput:
  post_mortems: PostMortem[] (since last learning cycle)
  current_interaction_graph: InteractionGraph
  current_regime_weights: RegimeWeightMatrix
  current_calibration: CalibrationParams
  current_hypothesis: HypothesisVersion
  historical_scores: ScoreHistory (rolling window)
```

---

## Learning Outputs

```
LearningOutput:
  proposed_weight_changes: WeightChange[]
  proposed_calibration_changes: CalibrationChange[]
  proposed_regime_changes: RegimeWeightChange[]
  proposed_structural_changes: StructuralChange[] (require approval)
  evidence_summary: string
  confidence_in_changes: float
  learning_cycle_id: uuid
```

---

## Interaction Weight Updates (System Loop Only)

### Update Rule (V1 — Driven by State-Transition Score)

```
For each edge (source → target):
  
  1. Compute edge_system_score from state-transition predictions
     (see SCORING_FRAMEWORK.md — System Loop)
  
  2. If evidence_count < MIN_EVIDENCE (default: 30):
     → No weight change. Insufficient data.
  
  3. Compute target_weight_adjustment:
     target_adjustment = learning_rate × (edge_system_score - 0.5) × 2
  
  4. Apply bounded step:
     new_weight = current_weight + clamp(target_adjustment, -MAX_STEP, +MAX_STEP)
     new_weight = clamp(new_weight, -1.0, 1.0)
  
  5. Walk-forward validate on holdout transitions before applying
  
  6. Increment evidence_count
```

**Do not use:** `interaction_score = source_layer_forecast × edge_weight` against SPX outcomes. That formula is retired.

### Parameters

| Parameter | Default | Rationale |
|-----------|---------|-----------|
| `learning_rate` | 0.03 | Slower than prior; transition data is sparse |
| `MAX_STEP` | 0.03 | Max weight change per cycle |
| `MIN_EVIDENCE` | 30 | Minimum state-transition predictions per edge |
| `decay_factor` | 0.995 | Applied to historical transition scores in rolling window |

### Example

Edge L1→L2 (credit → macro) has weight 0.6. Last 15 post-mortems score this interaction at 0.72 (credit conditions predicted macro direction well).

```
target_adjustment = 0.05 × (0.72 - 0.5) × 2 = 0.022
new_weight = 0.6 + 0.022 = 0.622 (within MAX_STEP)
```

If interaction scored 0.35 (poor):

```
target_adjustment = 0.05 × (0.35 - 0.5) × 2 = -0.015
new_weight = 0.6 - 0.015 = 0.585
```

---

## Regime-Conditional Weight Learning

Layer importance varies by regime. The system maintains a weight matrix:

```
regime_weights[regime][layer] = importance_weight (sum to 1.0 per regime)
```

### Update Rule

After each post-mortem:

```
1. Identify regime at forecast time
2. For each layer, record layer_score in regime bucket
3. Every LEARNING_CYCLE (default: monthly):
   
   For each regime with evidence_count >= MIN_REGIME_EVIDENCE (20):
     raw_weight[layer] = rolling_mean(layer_score in regime) over last N cycles
     regime_weights[regime] = softmax(raw_weight / temperature)
   
   temperature = 2.0 (higher = more uniform; lower = more concentrated)
```

### Regime Weight Constraints (Output Loop)

- No single layer > 0.40 in any regime for **output** composition
- **L5 + L6 combined** capped at 0.35 in all regimes
- L6 alone capped at 0.25
- Minimum weight floor: 0.05
- Five regimes: `liquidity_expansion`, `liquidity_contraction`, `growth_expansion`, `growth_contraction`, `dislocation`
- `dislocation`: MIN_REGIME_EVIDENCE = 20; conclusions exempt if N < 20

---

## Confidence Calibration

Layers state confidence [0, 1]. Over time, confidence should match actual accuracy.

### Calibration Tracking

For each layer, maintain calibration bins:

```
bins = [0.0-0.1, 0.1-0.2, ..., 0.9-1.0]

For each forecast:
  record (stated_confidence, was_correct) in appropriate bin

calibration_error[layer] = Σ |bin_actual_accuracy - bin_midpoint| / num_bins
```

### Calibration Adjustment

```
If layer is overconfident (states 0.8, actual accuracy 0.55):
  calibration_factor[layer] *= 0.98 (reduce future stated confidence)

If layer is underconfident (states 0.5, actual accuracy 0.70):
  calibration_factor[layer] *= 1.02 (increase future stated confidence)

Applied: stated_confidence_adjusted = stated_confidence × calibration_factor
Bounded: calibration_factor ∈ [0.7, 1.3]
```

Auto-applied. No human approval needed.

---

## Structural Change Proposals

When evidence suggests the interaction graph structure itself is wrong:

### Triggers

| Trigger | Proposal |
|---------|----------|
| Edge weight near 0 for 50+ cycles despite high evidence | Remove edge |
| Layer pair consistently co-moves but no edge exists | Add edge (hypothesized) |
| Feedback edge (e.g., L6→L1) scores > 0.65 for 30+ cycles | Promote feedback to confirmed |
| Hierarchy hypothesis scores worse than alternative | Switch hypothesis version |

### Proposal Format

```
StructuralChange:
  change_type: enum [add_edge, remove_edge, promote_feedback, switch_hypothesis]
  description: string
  evidence: EvidenceSummary
  expected_impact: string
  risk_assessment: string
  status: enum [proposed, approved, rejected, deferred]
  proposed_by: learning_cycle_id
  reviewed_by: human | null
  review_date: datetime | null
```

### Human Review Required

Structural changes are **never auto-applied**. They appear in a review queue:

```
umsm propose list          # Show pending structural changes
umsm propose show <id>     # Detail with evidence
umsm propose approve <id>  # Apply change
umsm propose reject <id>    # Dismiss with reason
```

---

## Hypothesis Versioning

The linear hierarchy (L1→L2→...→L6) is one hypothesis. Alternatives:

| Hypothesis ID | Structure | Description |
|---------------|-----------|-------------|
| `H-linear` | L1→L2→L3→L4→L5→L6 | Default linear cascade |
| `H-parallel` | L1,L2 → L3,L4 → L5,L6 | Parallel macro/credit then sentiment/fundamentals |
| `H-feedback` | Linear + L6→L3, L6→L1, L3→L6 | Linear with explicit feedback loops |
| `H-lateral-L5` | Linear but L5 reads all layers | Quant as integration layer |
| `H-fast-slow` | {L1,L2} slow / {L3,L6} fast / {L4,L5} medium | Time-scale decomposition |

### A/B Testing Hypotheses

```
1. Run two hypothesis versions in parallel (shadow mode)
2. Both produce forecasts; only active hypothesis drives composite
3. Score both independently
4. After 50+ cycles, compare calibration and accuracy
5. Propose switch if alternative beats active by > 5% on calibration
6. Human approves switch
```

---

## Anti-Overfitting Safeguards

### 1. Bounded Step Size
No parameter changes more than `MAX_STEP` per cycle. Prevents wild swings from a single outlier post-mortem.

### 2. Minimum Evidence Threshold
No learning until `MIN_EVIDENCE` post-mortems accumulated. Prevents learning from 3 data points.

### 3. Walk-Forward Validation

```
Split post-mortems into:
  - Training window: oldest 70%
  - Validation window: most recent 30%

Apply proposed weight changes to training data.
Score on validation data.
Only apply if validation score improves (or doesn't degrade > 2%).
```

### 4. Weight Change Decay

```
If weight has changed direction 3+ times in last 10 cycles:
  → Freeze weight for 5 cycles (oscillation detected)
  → Log warning: "Edge L1→L3 oscillating; possible noise"
```

### 5. Regime Holdout

```
When learning regime-conditional weights:
  Hold out most recent occurrence of each regime.
  Validate weight changes against holdout.
  Prevents overfitting to last regime instance.
```

### 6. Complexity Penalty

```
model_complexity = num_active_edges + num_regime_overrides
If complexity increases but validation score doesn't improve:
  → Reject structural change
  → Prefer simpler model (Occam's razor)
```

### 7. Learning Rate Decay

```
effective_learning_rate = base_learning_rate / (1 + decay × total_cycles)
```

Learning slows as the system matures, preventing late-stage overfitting.

---

## Post-Mortem Engine Specification

### Automated Decomposition

For each completed forecast cycle:

```
Step 1: Record outcomes
  - Fetch realized values for all layer targets and composite target
  - Classify regime at outcome date
  - Note if regime changed during horizon

Step 2: Score system track
  - State-transition hit/miss per edge
  - Timing within lag window
  - System loop composite

Step 3: Score output track (if forecasts exist)
  - Layer domain scores (not causal attribution)
  - Output calibration and directional

Step 4: Attribute (heuristic)
  - Rank layers by domain score — label as heuristic_rank, not causal
  - Flag if L5+L6 combined weight > 0.35

Step 5: Generate narrative (template-based)

Step 6: Propose adjustments
  - System loop → edge weights, lag bounds
  - Output loop → calibration, regime output weights
```

### Narrative Insight Generation (V1 — Rule-Based)

```
if worst_layer == L6 and composite_wrong:
  insight = "Technical layer drove incorrect forecast. Check if upstream layers disagreed."
  
if high_dissent and composite_wrong:
  insight = "High layer disagreement preceded error. Dissent signal was valid."
  
if regime_changed during horizon:
  insight = "Regime shift during forecast horizon. Scores may not reflect layer quality."
  
if best_layer disagreed with composite and was_right:
  insight = "Layer {x} was correct but underweighted. Consider increasing weight."
```

---

## Learning Cycle Cadence

| Trigger | Action |
|---------|--------|
| Each outcome recorded | Score + post-mortem (immediate) |
| Every 10 post-mortems | Calibration adjustment (auto) |
| Every 20 state-transition outcomes | Interaction weight update (system loop, if evidence gate met) |
| Monthly | Regime weight update + learning report |
| Quarterly | Structural change review + hypothesis evaluation |
| On regime change | Freeze learning for 5 cycles (let new regime accumulate data) |

---

## Learning Audit Trail

Every change is logged:

```
LearningAuditLog:
  cycle_id: uuid
  timestamp: datetime
  change_type: enum [calibration, weight, regime, structural]
  entity_id: string (edge_id, layer_id, regime_id, hypothesis_id)
  old_value: json
  new_value: json
  evidence_count: int
  validation_score_before: float
  validation_score_after: float
  auto_applied: bool
  approved_by: string | null
```

Enables rollback:

```
umsm learn history --entity L1→L2 --last 10
umsm learn rollback --cycle <id>
```

---

## Questions the Learning Loop Must Answer

After sufficient cycles (100+), the system should produce evidence-based answers to:

| Question | How Answered |
|----------|-------------|
| What did we predict? | Forecast archive + post-mortem |
| What happened? | Outcome tracker |
| Which layer was right? | Layer scores in post-mortem |
| Which layer was wrong? | Layer scores in post-mortem |
| Which combinations were predictive? | Interaction scores ranked |
| Which interactions mattered most? | Learned edge weights vs initial |
| What relationships appear strongest? | Top-N edges by weight × confidence |
| Is the hierarchy correct? | Hypothesis A/B test results |
| Is learning improving forecasts? | Calibration trend over time |
| Are we overfitting? | Walk-forward validation trend |

---

## Failure Modes of the Learning System

| Failure | Detection | Response |
|---------|-----------|----------|
| Weight oscillation | Same edge flips sign 3+ times in 10 cycles | Freeze edge; increase MIN_EVIDENCE |
| Layer dominance | One layer weight > 0.40 in regime | Cap enforced; investigate layer |
| Learning plateau | No score improvement over 50 cycles | Report; consider structural change |
| Overfitting | Training score improves, validation degrades | Reject changes; reduce learning rate |
| Consensus convergence | All layers converge to same state | Alert; check for data redundancy |
| Recency bias | Weights reflect only last regime | Regime holdout validation |
| Gaming | Scores improve but forecasts don't | Separate calibration from accuracy audits |

---

## What Recursive Learning Is NOT

- **Not reinforcement learning** — no reward maximization without attribution
- **Not neural network training** — no backprop through the system
- **Not parameter optimization** — no grid search over layer logic
- **Not automatic strategy selection** — no trade decision logic
- **Not self-modifying code** — layer modules don't rewrite themselves

The learning system adjusts **weights and calibration within a fixed architecture**. Structural changes require human approval. Layer logic changes require human implementation.

---

## Maturity Model

| Stage | Cycles | Learning Capability |
|-------|--------|-------------------|
| **Infant** | 0–30 | No learning. Snapshots + state collection only. |
| **Adolescent** | 30–100 | Output calibration only. System loop collects transitions. |
| **Mature** | 100–200 | System-loop weight learning active. Output loop calibration. |
| **Experienced** | 200+ | Structural proposals; hypothesis A/B. |
| **Expert** | 500+ | Regime-conditional structural learning (Phase 6+). |

Do not enable weight learning before 30 cycles. Do not propose structural changes before 100.
