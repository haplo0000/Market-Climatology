# Phase 2D Plan — L5 Quantitative Relationships

**Status:** Planning only — no implementation  
**Authority:** `docs/LAYER_DEFINITIONS.md`, `docs/DATA_SOURCES.md` (R2/R3), `docs/MODEL_INTELLIGENCE_METRICS.md`, `docs/RECURSIVE_LEARNING.md`, Phase 2A–2C UMSM platform  
**Scope:** Define L5 before code. Does not modify `mve/`, L1–L4/L6 estimators, or add forecasts/trading/learning.

---

## Rule L5-A (permanent — layer states only)

> **L5 = cross-layer structure only.**  
> No raw prices, returns, factor returns, forecasts, learning, or trading signals.

| Allowed | Forbidden |
|---------|-----------|
| Layer states from `layer_states` (L1–L4, L6) | `observations` table / OHLCV / returns |
| Same-`as_of` phase, confidence, staleness | Analyst data, paid feeds |
| Pre-registered polarity / tension maps | ML, correlation fitting on holdout |
| Static seed interaction graph (read-only) | Weight learning, edge updates |
| Snapshot `dissent_map` population | Scanner ranks, trade triggers |
| | Forecasts or price-direction outputs |

L5 is a **meta-layer**. It integrates subsystem states; it does not observe markets directly.

---

## Executive summary

L5 answers: **How do the active subsystem layers relate to each other right now?**

With L1, L2, L3, L4, and L6 active, the upstream gate for L5 (per `LAYER_DEFINITIONS.md`) is **met**. L5 should translate **existing layer states** into measurable cross-layer structure: agreement, dissent, transitions, redundancy, and regime consistency.

**L5 is not:**
- A price model (that is L6)
- A scanner or signal engine
- A forecast or learning module

**Stage 1 (proposed Step I):** Rule-based meta-estimator reading same-day layer states only; populates `quantitative_phase` plus structured outputs that feed `dissent_map` in SystemSnapshot.

**Recommendation:** **Proceed to Step I after plan approval** — activate L5 Stage 1 once polarity maps are frozen and shadow validation on fixed crisis dates passes (see §9). Do **not** remain stub indefinitely now that five observatories are live.

---

## 1. What L5 should measure

### Core question

**Are subsystem layers telling a coherent story, and where do they disagree?**

L5 measures **relationships between layer states**, not the states themselves. Each upstream layer owns its observatory; L5 owns **integration structure**.

### Dimensions (Stage 1 → Stage 2)

| Dimension | Meaning | Stage 1 proxy |
|-----------|---------|---------------|
| **Layer agreement** | How many active layers share compatible directional bias | Polarity agreement score across L1–L4, L6 |
| **Layer dissent** | Which pairs conflict materially | Opposing-polarity pairs + magnitude |
| **Transition relationships** | Who changed phase recently, and together | Same-day / recent co-transitions vs prior `as_of` |
| **Redundancy** | Pairs that move together without adding information | Pre-registered overlap pairs (e.g. L2↔L4 INDPRO) |
| **Regime consistency** | Whether coarse regime (L1+L2) matches broader layer agreement | Regime vs system-wide polarity tension |

### What L5 does **not** measure

| Excluded | Belongs to |
|----------|------------|
| Trend, SMA, support/resistance | **L6** |
| Credit spreads, unemployment, CPI | **L1 / L2** |
| Sentiment level | **L3** |
| Production / capacity activity | **L4** |
| Price direction probability | **Forecast composer (Phase 3+)** |
| Edge weight learning | **Recursive learning (forbidden Phase 2)** |

### Outputs (candidate fields)

**Primary field (enum):** `quantitative_phase` — coarse integration label for snapshot readability.

| Phase (proposed) | Meaning |
|------------------|---------|
| `fragmented` | Low agreement; multiple high-confidence dissent pairs |
| `mixed` | Moderate agreement; localized dissent |
| `aligned` | High agreement across active layers |
| `redundant` | High agreement **and** redundancy flags elevated (false consensus risk) |
| `transitioning` | Elevated same-window phase flips across layers |

**Structured metrics (in `state_data`, not separate ingest):**

```yaml
cross_layer_coherence: float      # 0–1, from agreement
system_tension_score: float       # 0–1, from weighted dissent
agreement_count: int              # layers sharing modal polarity
dissent_pairs: list               # e.g. [{"pair": "L3-L6", "reason": "opposing_polarity"}]
redundancy_flags: list            # e.g. ["L2-L4_indprod_overlap"]
regime_consistency: enum          # consistent | partial | inconsistent
transition_summary: object        # flips vs prior date, co-transition count
leading_layers: list              # Stage 1: layers that flipped first in window (heuristic)
lagging_layers: list              # Stage 1: layers that flipped after others
```

**Snapshot artifact:** populate `dissent_map` from L5 `dissent_pairs` (today empty `[]` in composer).

---

## 2. How L5 differs from L6 technical behavior

| Aspect | **L5 Quantitative Relationships** | **L6 Technical Price Behavior** |
|--------|-----------------------------------|----------------------------------|
| **Input** | Layer states (phases, confidence, staleness) | OHLCV (`spx_close` observations) |
| **Question** | Do subsystems agree? | What is price structure? |
| **Domain** | Cross-layer integration | Single-market price symptom |
| **Method (Phase 2)** | Rule-based polarity / dissent maps | SMA trend rules (MVE 1.3) |
| **Time scale** | Structural coherence (days–weeks) | Daily price structure |
| **Feedback risk** | L6 state can echo L3 psychology | Price salience dominates attention |
| **Role in snapshot** | Meta-layer; fills `dissent_map` | One observatory among five inputs to L5 |

**Critical separation:** L6 answers “what is price doing?” L5 answers “what is the **relationship** between credit, macro, psychology, business activity, and price **states**?” L5 may **read** L6’s `market_structure` phase as one input; it must not re-derive trend from prices.

**Anti-collapse rule:** L5 treats L6 as **one layer of five**, not the truth layer. Combined L5+L6 influence on any downstream composite remains capped per `PHASE_1_REVIEW.md` (0.35) — relevant for Phase 3+, not Phase 2D implementation.

---

## 3. How L5 uses existing layer states (not raw price)

### Input contract

L5 reads **only** from `layer_states` for the same `as_of` date (and optionally prior dates for transitions):

| Source layer | Field read | Use in L5 |
|--------------|------------|-----------|
| L1 | `credit_cycle_phase` | Polarity map → credit bias |
| L2 | `growth_phase` | Polarity map → growth bias |
| L3 | `psychology_phase` | Polarity map → risk appetite |
| L4 | `corporate_health_phase` | Polarity map → business activity |
| L6 | `market_structure` | Polarity map → price structure symptom |
| All | `confidence`, `staleness_hours` | Weight agreement / dissent |
| Composer | `regime_code` (L1+L2) | Regime consistency check |

**Forbidden reads:**
- `observations` (including `spx_close`, VIX, spreads)
- Raw `state_data.inputs` numeric series (would bypass layer encapsulation)
- Future layer states (`release_date > as_of`)

### Build-order note (implementation constraint)

Current `layers build` runs L1→L6 sequentially per date. L5 executes **before** L6 in `LAYER_MAP`. Stage 1 must either:

1. **Two-pass build** — Pass 1: L1–L4, L6; Pass 2: L5 (preferred for clarity), or  
2. **Reorder** — L5 after L6 within each date (minimal order change), or  
3. **Defer L6 read** — L5 uses prior-day L6 for transitions only; same-day L6 excluded (not preferred).

**Plan preference:** Reorder to L1, L2, L3, L4, L6, **L5** per date, or two-pass. Document in Step I plan.

### Polarity maps (pre-registered, frozen before coding)

Map each layer phase to `polarity ∈ {-1, 0, +1}` (bearish / neutral / bullish **for system integration**, not trading):

| Layer | Phase | Polarity |
|-------|-------|----------|
| L1 | `contraction` | -1 |
| L1 | `late_cycle` | 0 |
| L1 | `expansion` | +1 |
| L2 | `contraction` | -1 |
| L2 | `slowdown` | 0 |
| L2 | `expansion` | +1 |
| L3 | `fear`, `caution` | -1 |
| L3 | `neutral` | 0 |
| L3 | `optimism`, `euphoria` | +1 |
| L4 | `deteriorating`, `weak` | -1 |
| L4 | `stable` | 0 |
| L4 | `strong`, `exceptional` | +1 |
| L6 | `downtrend` | -1 |
| L6 | `range` | 0 |
| L6 | `uptrend` | +1 |

Neutral phases contribute to agreement only when paired with other neutrals; they do not resolve dissent between +1 and -1.

**Confidence weighting:**  
`effective_polarity = polarity * confidence` (or exclude layers with `confidence < 0.35` from agreement numerator — freeze in Step I).

---

## 4. Candidate outputs (detail)

### 4.1 Layer agreement

```
active_layers = [L1, L2, L3, L4, L6] where snapshot active == true
weighted_polarity[l] = polarity[l] * confidence[l]
agreement_score = |sum(weighted_polarity)| / sum(|weighted_polarity|)   # 0–1
cross_layer_coherence = agreement_score   # alias for MODEL_INTELLIGENCE_METRICS A2
```

| `agreement_score` | Interpretation |
|-------------------|----------------|
| < 0.40 | Fragmented |
| 0.40 – 0.70 | Mixed |
| > 0.70 | Aligned |

### 4.2 Layer dissent

For each unordered pair `(i, j)` where `polarity[i] * polarity[j] < 0` and both `confidence >= threshold`:

```json
{
  "pair": "L3-L6",
  "source_layers": ["L3", "L6"],
  "polarities": {"L3": -1, "L6": +1},
  "dissent_strength": 0.82,
  "reason": "opposing_polarity"
}
```

`dissent_strength = min(conf_i, conf_j) * |pol_i - pol_j| / 2`  
`system_tension_score = mean(dissent_strength)` across dissenting pairs (0 if none).

**High-priority pairs to always surface when dissenting:**

| Pair | Hypothesis |
|------|------------|
| L1–L2 | Credit vs growth divergence |
| L2–L4 | Macro vs business activity (INDPRO overlap risk) |
| L3–L6 | Psychology vs price structure |
| L1–L6 | Liquidity vs market trend |

### 4.3 Transition relationships

Compare current phase vs prior calendar date (or prior row in `layer_states`) per layer:

| Metric | Definition |
|--------|------------|
| `flip_count` | Layers whose phase changed since prior `as_of` |
| `co_transition` | ≥2 layers flipped on same `as_of` |
| `leading_layers` | Layers that flipped while paired layer had not (within 5d window) — Stage 1 heuristic |
| `lagging_layers` | Layers that flipped after partner layer in window |

**Stage 1 window:** 5 trading days (configurable). No Granger / no learned lead-lag.

`quantitative_phase = transitioning` when `flip_count >= 2` and `co_transition == true`.

### 4.4 Redundancy

Pre-registered pairs where **high agreement is expected** and does not increase confidence:

| Pair | Reason |
|------|--------|
| **L2–L4** | Shared INDPRO signal (documented Phase 2C) |
| **L3–L6** | Psychology often coincident with price (feedback edge) |

```json
{
  "pair": "L2-L4",
  "reason": "indprod_shared_signal",
  "same_polarity": true,
  "both_confidence_high": true
}
```

`quantitative_phase = redundant` when `agreement_score > 0.70` **and** ≥1 redundancy flag with same polarity.

**Does not block agreement** — flags false consensus for operators and metrics A4.

### 4.5 Regime consistency

Composer regime (`classify_regime(L1, L2)`) vs L5 agreement:

| `regime_code` | Expected broad bias |
|---------------|---------------------|
| `liquidity_expansion` | Positive / aligned |
| `growth_expansion` | Positive / aligned |
| `growth_contraction` | Mixed to negative |
| `liquidity_contraction` | Negative / mixed |
| `dislocation` | Fragmented |

`regime_consistency`:
- **consistent** — regime implied bias matches modal layer polarity
- **partial** — regime matches L1+L2 only, dissent elsewhere
- **inconsistent** — regime says expansion but `agreement_score < 0.40` with majority negative polarity

---

## 5. Minimal Stage 1 implementation (proposed Step I)

### Scope

| In scope | Out of scope |
|----------|--------------|
| `umsm/layers/l5.py` replacing stub | Factor returns (Kenneth French) |
| Polarity maps in `config/layers.yaml` | Rolling correlation matrices |
| Read `layer_states` for same `as_of` | Reading `observations` |
| `dissent_map` in composer from L5 | Interaction graph weight learning |
| `quantitative_phase` enum (5 values) | Forecasts |
| Report / status / health updates | Trading / scanning |
| Tests on fixed dates | ML / tuning on holdout |

### Estimator sketch

```
estimator_version: v1-rules-l5-stage1
inputs: layer_states[L1,L2,L3,L4,L6] for as_of + prior as_of
outputs: quantitative_phase, cross_layer_coherence, system_tension_score,
         dissent_pairs, redundancy_flags, regime_consistency, transition_summary
confidence: f(active_layer_count, mean(confidence), staleness_penalty)
```

**Confidence (initial):**

```
base = 0.25 * (active_layers_with_valid_phase / 5)
+ 0.15 * mean(confidence L1-L4, L6)
- staleness_penalty (max staleness > 720h → -0.10)
cap 0.75 Stage 1
```

### Config addition (`config/layers.yaml`)

```yaml
l5:
  status: "active"
  field: "quantitative_phase"
  values: ["fragmented", "mixed", "aligned", "redundant", "transitioning"]
  rule_l5a: "layer_states_only"
  min_confidence_for_vote: 0.35
  transition_window_days: 5
  redundancy_pairs:
    - ["L2", "L4", "indprod_shared_signal"]
    - ["L3", "L6", "psychology_price_feedback"]
  polarity_maps: { ... }   # see §3
  rules:
    fragmented:
      agreement_max: 0.40
      tension_min: 0.50
    aligned:
      agreement_min: 0.70
      tension_max: 0.35
    redundant:
      agreement_min: 0.70
      redundancy_min: 1
    transitioning:
      co_transition_min: 2
    default: "mixed"
```

### Files (Step I — when approved)

| Action | Path |
|--------|------|
| Create | `umsm/layers/l5.py` |
| Create | `tests/test_l5_stage1_*.py` |
| Create | `docs/PHASE_2D_STEP_I_PLAN.md`, `docs/PHASE_2D_STATUS.md` |
| Modify | `config/layers.yaml`, `umsm/layers/engine.py` (build order) |
| Modify | `umsm/snapshot/composer.py` (`L5` active; `dissent_map` from L5) |
| Modify | `umsm/snapshot/report.py`, `umsm/cli/status.py` |
| Remove / retire | `umsm/layers/l5_stub.py` (or keep as thin re-export) |

**No migration required** if L5 uses only existing `layer_states`.

### CLI surface (unchanged)

```powershell
python -m umsm layers build
python -m umsm snapshot build
python -m umsm report latest
python -m umsm report health
```

---

## 6. Risks

| ID | Risk | Likelihood | Impact | Mitigation |
|----|------|------------|--------|------------|
| R-L5-1 | **L6 dominates integration** | High | L5 becomes price echo | L6 = 1/5 inputs; redundancy flag L3–L6; Rule L5-A |
| R-L5-2 | **Polarity map arbitrariness** | High | Low credibility | Freeze maps in yaml + this doc; no holdout tuning |
| R-L5-3 | **L2–L4 false alignment** | High | Inflated coherence | Redundancy pair pre-registered |
| R-L5-4 | **Build order bug** | Medium | L5 missing same-day L6 | Reorder L5 after L6 or two-pass build |
| R-L5-5 | **Circular reads** | Low | Architectural breach | L5 never writes other layers; read-only |
| R-L5-6 | **Price leakage via inputs** | Medium | Rule violation | Ban reads of `state_data.inputs`; phases only |
| R-L5-7 | **Neutral phase ambiguity** | Medium | Agreement noise | Neutrals count as half-weight in agreement |
| R-L5-8 | **dissent_map schema drift** | Low | Report breakage | Freeze JSON shape in Step I |
| R-L5-9 | **Stub overstay** | Medium | Empty dissent_map forever | Activate Stage 1 after gate met |
| R-L5-10 | **Operator misreads as signal** | High | Misuse | Naming: `quantitative_phase` not `signal`; docs + report labels |

---

## 7. Tests (Step I)

| Test | Assertion |
|------|-----------|
| `test_aligned_all_bullish` | All +1 polarities → `aligned`, high coherence |
| `test_fragmented_l3_l6` | Fear + uptrend → dissent pair L3–L6, `fragmented` or `mixed` |
| `test_redundant_l2_l4` | Same polarity high conf → redundancy flag |
| `test_transitioning_co_flip` | 2+ layers change phase same day → `transitioning` |
| `test_regime_inconsistent` | Expansion regime + all negative polarities → `inconsistent` |
| `test_no_observations_read` | Estimator SQL / mocks: no `observations` access |
| `test_l6_price_not_in_inputs` | `state_data.inputs` empty or layer-state keys only |
| `test_build_order_l6_before_l5` | Same-day L6 phase reflected in L5 |
| `test_snapshot_dissent_map_populated` | Composer writes non-empty `dissent_map` when dissent exists |
| `test_upstream_unchanged` | L1–L4, L6 phases identical before/after L5 activation |
| `test_stub_replaced` | Latest snapshot L5 `active==true`, phase != `awaiting_upstream_layers` |

**Fixture dates (manual validation):**

| Date | Expected character |
|------|-------------------|
| 2008-10-10 | High fragmentation / tension |
| 2020-03-16 | Transitioning, multi-layer flips |
| 2021-12-31 | Mixed (growth vs inflation era) |
| 2026-06-24 (latest) | Fear (L3) + uptrend (L6) → L3–L6 dissent |

---

## 8. Interaction with existing artifacts

| Artifact | L5 relationship |
|----------|-------------------|
| `interaction_graph` (seed) | **Read-only** hypothesis context; Stage 1 does not update weights |
| `regime_code` | L5 computes **consistency with** regime; does not replace regime |
| `dissent_map` | **Owned by L5** when active |
| `MODEL_INTELLIGENCE_METRICS` A2 | `cross_layer_coherence` from L5 |
| `MODEL_INTELLIGENCE_METRICS` A4 | Redundancy flags feed independence audits |
| MVE `mve/` | **No touch** |

---

## 9. Should L5 become active now?

### Upstream gate status

| Gate | Status |
|------|--------|
| L1 active | ✅ |
| L2 active | ✅ |
| L3 active | ✅ |
| L4 active | ✅ |
| L6 active | ✅ |
| L5 reads layer states only | ✅ (design) |
| No learning / forecasts | ✅ (Phase 2D scope) |

**Gate met.** Remaining stub is a **documentation and implementation choice**, not a data blocker.

### Recommendation: **Activate Stage 1 in Phase 2D (Step I) — not immediately in this planning PR**

| Option | Verdict |
|--------|---------|
| **Remain stub** | ❌ — `dissent_map` stays empty; A2 coherence unavailable; five observatories without integration |
| **Activate Stage 1 now (after Step I)** | ✅ **Recommended** — low risk, rule-based, fulfills L5 purpose |
| **Defer to Phase 3** | ❌ — contradicts met upstream gate; stub overstay (R-L5-9) |

### Conditions before flipping `LAYER_ACTIVE["L5"]`

1. **Approve** this plan + frozen polarity maps (§3).  
2. **Shadow run** on ≥4 fixed dates (§7 fixtures) — operator sign-off.  
3. **Resolve** build order (L6 before L5 per date).  
4. **Accept** that L5 outputs are **diagnostic**, not actionable trade signals.  
5. **No** `observations` ingest for L5 (Rule L5-A audit in tests).

### Suggested sequence

| Step | Task |
|------|------|
| 2D | This plan — approval |
| I0 | Build-order spike + shadow L5 on historical `layer_states` |
| I1 | `config/layers.yaml` + `estimate_l5` |
| I2 | Composer `dissent_map` + report/status |
| I3 | Tests + full pipeline rebuild |
| I4 | `PHASE_2D_STATUS.md` complete |

**Do not activate** if stakeholders want rolling correlations / lead-lag as minimum bar — that is **Stage 2**, not a blocker for Stage 1.

---

## 10. Stage 2 preview (out of scope for 2D)

Deferred until Stage 1 validated:

- Rolling 90d phase co-change rates (still no raw price)
- Lead-lag on **phase transitions** (event-based, not return correlation)
- `dominant_state_pairs` from transition counts
- Optional Kenneth French factor returns for **validation only** (not inputs)
- Dissent persistence score (days in current dissent state)

---

## 11. References

- `docs/LAYER_DEFINITIONS.md` — Layer 5: Quantitative Relationships
- `docs/DATA_SOURCES.md` — R2 (stub), R3 (layer states only)
- `docs/MODEL_INTELLIGENCE_METRICS.md` — A2 coherence, A4 independence
- `docs/PHASE_1_REVIEW.md` — L5 redefine, L5+L6 cap, price L6-only
- `docs/PHASE_2C_STATUS.md` — L4 complete; L2–L4 overlap documented
- `config/layers.yaml` — active layer phases (polarity source)
- `umsm/snapshot/composer.py` — `dissent_map: []` today
- `umsm/snapshot/regime.py` — regime consistency reference
