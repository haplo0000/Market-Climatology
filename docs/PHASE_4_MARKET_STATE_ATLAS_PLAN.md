# Phase 4 Plan — Market State Atlas

**Status:** Planning only — no implementation  
**Goal:** Transform UMSM snapshots into a **searchable market-state atlas** — historical analogy and pattern discovery for human understanding  
**Mission:** Market-state intelligence only (`docs/UMSM_MISSION_LOCK.md`)  
**Prerequisites:** Stabilization reporting, episode library (E1–E8), usage review (recommended before build)

**Out of scope:** Forecasts, composer, learning, trading, alpha claims, layer rule changes, `mve/` modifications, outcome-conditioned ranking (returns, drawdown as sort keys).

**Deliverable after execution (not now):** `docs/PHASE_4_ATLAS_SPEC.md` + browse interface spec (format TBD post–usage review)

---

## Executive summary

Today UMSM answers: *What is the market state on date D?*  
The atlas answers: *What days looked like this? What stress episodes resemble today? How rare is this combination?*

This is **retrospective intelligence** — searching **~10,200** daily snapshots (1986–2025) by **state similarity**, not predicting what happens next. Analog dates are presented with **staleness caveats**, **dissent context**, and links to `report explain-date` — never as trade signals.

P3 null results imply: **do not** build the atlas to predict L6 flips or L2 deterioration. Build it to **navigate history** when humans ask "have we been here before?"

---

## Concept

```
SystemSnapshot (point)  →  Atlas entry (indexed state vector + metadata)
                              ↓
                    search / filter / nearest neighbors
                              ↓
                    historical analog set + episode landmarks
                              ↓
                    human reads explain reports — no forward claim
```

**Atlas entry** (per `snapshot_date`): frozen extract from `system_snapshots` — no new estimators.

---

## Relationship to prior phases

| Phase | Contribution to atlas |
|-------|----------------------|
| **2E** | Episode library E1–E8; overlap docs (L2–L4, L3–L6); L5 low alignment |
| **P3** | Similarity must not imply forecast skill; layer-native features matter |
| **Stabilization** | `explain`, `staleness`, `episode` CLI — atlas links to these |
| **Usage review** | Informs browse UX priority (planned `docs/USAGE_REVIEW_REPORT.md`) |

---

## 1. How should market states be grouped?

Use **tiered grouping** — coarse buckets for browse, fine signatures for search. Never a single taxonomy; users descend tiers.

### Tier A — Regime (coarsest)

**Source:** `interaction_graph.regime_code` (L1+L2 classifier)

| Regime | Role |
|--------|------|
| `liquidity_expansion` | Browse bucket |
| `liquidity_contraction` | Browse bucket |
| `growth_expansion` | Browse bucket |
| `growth_contraction` | Browse bucket |
| `dislocation` | Browse bucket |

**Use:** Landing page filters; expected frequency varies (see 2E regime distribution).

### Tier B — Layer phase tuple (core)

**Source:** L1–L6 `phase` strings

```
signature_phase = (L1_phase, L2_phase, L3_phase, L4_phase, L6_phase)
```

**Exclude L5 phase from tuple** — L5 is meta; include separately (Tier C).

**Cardinality:** Theoretically 3×3×5×5×3 = 675 combinations; **observed** << 675 (~10k days). Many tuples are **sparse or empty**.

**Use:** Exact-match groups ("all days with this five-tuple"); hash key for atlas index.

### Tier C — L5 meta-class

**Source:** L5 `quantitative_phase`

| Class | Approx. share (2E/P3 baseline) |
|-------|-------------------------------|
| `fragmented` | ~35% |
| `redundant` | ~33% |
| `mixed` | ~28% |
| `aligned` | ~3.5% |
| `transitioning` | ~1% |

**Use:** Split Tier B groups — same phases with `fragmented` vs `redundant` are **different atlas cells**.

### Tier D — Dissent signature

**Source:** `dissent_map` — sorted set of pair IDs (e.g. `{L3-L6, L1-L3}`)

| Pattern | Notes |
|---------|-------|
| **Empty** | No registered polarity opposition |
| **Contains L3-L6** | ~90% of W365 (2E) — common, not rare |
| **Multi-pair** | ≥3 pairs — stress indicator |
| **Rare pairs** | e.g. L2-L4 only — low frequency |

**Use:** Subdivide Tier C; critical for E8-like states (fear vs uptrend).

### Tier E — Coherence band

**Source:** L5 `cross_layer_coherence`

| Band | Range | Interpretation |
|------|-------|----------------|
| **low** | < 0.35 | Fragmented integration |
| **mid** | 0.35 – 0.70 | Normal disagreement |
| **high** | > 0.70 | Suspicious agreement (2E: check redundancy) |

**Use:** Sort within group; flag high-coherence + high-dissent contradictions for review.

### Tier F — Staleness class (browse modifier)

**Source:** `staleness_map` policy bands (`docs/STALENESS_POLICY.md`)

| Class | Rule |
|-------|------|
| `macro_fresh` | L2,L3,L4 all ≤30d |
| `macro_stale` | any of L2,L3,L4 >30d |
| `mixed` | else |

**Use:** **Filter**, not primary group — avoid matching a fresh-L6 day to a macro-stale historical twin without warning.

### Recommended primary atlas cell key

```
cell = (regime, signature_phase, L5_phase, dissent_signature)
```

Coherence band and staleness class are **annotations** on each cell member, not always part of the key (too sparse).

---

## 2. How should similarity be measured?

**Purpose:** Rank historical dates by **resemblance of state description** — not by subsequent returns.

### 2.1 Design principles

| Principle | Rule |
|-----------|------|
| **No outcome features** | Returns, vol, drawdown **excluded** from similarity |
| **Layer weights pre-registered** | Fixed before any browse UI tuning |
| **Dissent is first-class** | Not reducible to phase tuple alone |
| **Staleness penalty** | Mismatch on macro staleness class reduces score |
| **Explainability** | Every score decomposes into per-layer contributions |

### 2.2 Feature vector (per snapshot)

| Feature | Encoding | Weight (proposed) |
|---------|----------|-------------------|
| Regime | one-hot (5) | 0.10 |
| L1–L4, L6 phase | one-hot per layer | 0.12 each (0.60 total) |
| L5 phase | one-hot (5) | 0.10 |
| L5 coherence | scalar [0,1] | 0.05 |
| Dissent pairs | binary per unordered pair (10 pairs) | 0.15 |
| Polarity vector | L5 maps: 6 dims {-1,0,+1} | 0.10 |

**L3–L6 dissent alone does not define similarity** — downweight pair `L3-L6` in dissent vector (×0.3) because it is structurally common (2E).

### 2.3 Similarity metrics (pre-registered)

| Metric | Formula / use | Role |
|--------|---------------|------|
| **S1 — Phase Hamming** | Count of layers where phase differs (L1–L4,L6) | Fast filter; max 5 |
| **S2 — Weighted phase match** | Σ w_layer × 1[phase match] | Primary interpretable score |
| **S3 — Dissent Jaccard** | \|A∩B\| / \|A∪B\| on dissent pair sets | Tie-breaker |
| **S4 — Polarity cosine** | cos(polarity_vec_A, polarity_vec_B) | Captures opposition without identical phases |
| **S5 — Coherence proximity** | 1 − \|coh_A − coh_B\| | Secondary sort |
| **S6 — Staleness penalty** | −0.1 if macro staleness class differs | Fairness |

**Combined score (descriptive only):**

```
similarity = 0.55×S2_norm + 0.20×S3 + 0.15×S4 + 0.05×S5 + staleness_adj
```

No ML training; weights fixed in spec.

### 2.4 What similarity is NOT

| Forbidden | Why |
|-----------|-----|
| k-NN on forward returns | Alpha / trading creep |
| Learned embeddings from outcomes | Violates mission lock |
| SPX correlation as distance | L6-only dominance (P3-E0) |
| Omnibus PCA without dissent | Hides E8-type structure |

### 2.5 Validation (atlas-specific, not P3)

| Check | Pass |
|-------|------|
| E8 nearest neighbors include other high-dissent / fragmented days | Qualitative |
| Random pairs score lower than same-regime pairs | Sanity |
| Usage reviewers find top-5 analogs "plausible" (usage review T8) | Human |

---

## 3. How should rare states be detected?

**Purpose:** Flag **unusual descriptions** — not "buy" or "sell."

### 3.1 Rarity types

| Type | Detection | Example |
|------|-----------|---------|
| **R1 — Cell frequency** | Count in `cell` key < 0.5% of corpus (~51 days) | Rare phase tuple |
| **R2 — Layer phase marginal** | Layer phase global freq < 1% | L1 `contraction` |
| **R3 — L5 class marginal** | `aligned` < 5% | Already ~3.5% |
| **R4 — Dissent signature rare** | Pair combo freq < 0.1% | Unusual opposition pattern |
| **R5 — Coherence extreme** | coherence < 0.10 or > 0.85 | 2022-06-16 (0.0) |
| **R6 — Regime-phase inconsistency** | Heuristic rules (e.g. L1 expansion + L6 downtrend + low coherence) | Not automatic "risk" — flag for human |

### 3.2 Rarity score (0–1)

```
rarity = max(R1_percentile, R2_max_layer, R3_if_aligned, R4_if_rare_dissent)
```

Display: **common** / **uncommon** / **rare** / **very rare** (quartile labels on corpus).

### 3.3 Presentation rules

| Rule | Requirement |
|------|-------------|
| Show **count** | "This state occurred N times since 1986" |
| Show **last occurrence** | Before current date |
| Never imply **action** | "Rare therefore bullish" forbidden |
| Staleness caveat | Rare tuple with stale macro ≠ rare economy |

### 3.4 Atlas landmarks for rare states

Pre-registered **episode anchors** (E1–E8) are **labeled rare landmarks** even if cell frequency is moderate — human meaning exceeds frequency.

---

## 4. How should episode matching work?

**Purpose:** Connect atlas search to **named stress narratives** (episode library).

### 4.1 Episode as landmark set

Each episode E*k* defines:

| Field | Use |
|-------|-----|
| `primary_date` | Canonical snapshot |
| `anchors[]` | Additional dates (e.g. E1 Lehman week) |
| `window_days` | ±N calendar days around anchors |
| `narrative` | Human-readable label |

**No change** to episode registry (`umsm/snapshot/episodes.py` conceptual source).

### 4.2 Matching modes

| Mode | Query | Output |
|------|-------|--------|
| **M1 — Nearest episode** | Today's snapshot | Episode with highest mean similarity to anchor set |
| **M2 — Episode → dates** | Select E5 | All dates in corpus sorted by similarity to E5 primary |
| **M3 — Window digest** | E5 ±30d | Distribution of cells, regime, L5 classes in window |
| **M4 — Reverse** | Date D | "Closest episodes: E3 (0.82), E2 (0.71)" |

### 4.3 Episode distance

```
episode_sim(snapshot, E) = max( similarity(snapshot, anchor) for anchor in E.anchors )
```

Use **max** not mean — best anchor match (Lehman day vs week).

### 4.4 Episode match presentation

| Element | Required |
|---------|----------|
| Similarity score | Numeric + decomposition |
| Which anchor matched | Date |
| 2E rating (Plausible/Mixed) | From episode doc — not re-scored |
| Link | `report episode Ek`, `report explain-date` |
| **Not included** | "Therefore market will..." |

### 4.5 Pre-registered episode–state hypotheses (descriptive)

| Episode | Expected atlas signature (validate, not tune) |
|---------|-----------------------------------------------|
| E1 | liquidity_contraction, fear, deteriorating, fragmented/redundant |
| E8 | growth_contraction, fear + uptrend, L3–L6 dissent, fragmented |

Mismatch is a **documentation finding**, not a rule change trigger.

---

## 5. How should users browse historical analogs?

### 5.1 Browse modes (UX spec — implementation agnostic)

| Mode | User question | Mechanism |
|------|---------------|-----------|
| **B1 — Today’s analogs** | "What past days looked like now?" | k-NN on current snapshot (k=10 default) |
| **B2 — Filter browse** | "Show all `liquidity_contraction` + L3 fear" | Tier A+B filters |
| **B3 — Episode browser** | "Show me COVID window" | E5 window + M3 digest |
| **B4 — Cell browser** | "How often does this exact cell occur?" | Tier cell key lookup |
| **B5 — Timeline** | "When did L3–L6 dissent cluster?" | Dissent pair time series |
| **B6 — Rarity explorer** | "Show rare days" | Sort by rarity score |

### 5.2 Default k and diversity

| Parameter | Value | Rationale |
|-----------|-------|-----------|
| **k** | 10 | Human-digestible |
| **Min year gap** | Optional 2y between analogs | Avoid listing only adjacent stale days |
| **Diversity rule** | At least 3 distinct decades in top-10 if available | Prevent all analogs from one cluster |

### 5.3 Analog card (per result)

Each analog displays:

```
date | regime | (L1,L2,L3,L4,L6) | L5 phase | coherence | dissent pairs | similarity 0.XX
[staleness warning if macro_stale]
[link: explain-date] [link: episode if landmark]
```

**Forbidden on card:** forward return, "outcome after analog."

### 5.4 Optional descriptive follow-up (not forecast)

Allowed **historical fact** panel (separate, collapsed):

> "In the 21 trading days **after** analog date A (descriptive only), L6 phase changed on X% of comparable analogs in this cell."

This is **cell statistics**, not a prediction for today — label **"historical base rate, not forecast."** Usage review must approve wording.

### 5.5 Interface channels (priority)

| Channel | Priority | Notes |
|---------|----------|-------|
| CLI `umsm atlas …` | P0 | Matches stabilization pattern |
| Static HTML / markdown index | P1 | Offline browse |
| Notebook examples | P2 | Research |
| GUI | Deferred | Post–usage review |

### 5.6 CLI command sketch (spec only)

```
umsm atlas analogs              # today / latest
umsm atlas analogs --date DATE
umsm atlas cell --date DATE     # cell membership count
umsm atlas rare --top 20
umsm atlas episode E5
umsm atlas match-episodes --date DATE
```

---

## 6. How should dissent and coherence affect matching?

### 6.1 Problem

Phase tuple alone **misses** E8: L3 fear + L6 uptrend can co-exist with many phase combinations. P3 showed **cross-layer phase** poorly predicts transitions; **dissent** is where L5 adds descriptive value (2E G4).

### 6.2 Coherence rules

| Coherence | Matching behavior |
|-----------|-------------------|
| **low** (<0.35) | Prefer matches with low coherence; **do not** match to `redundant`/high-coherence solely on shared L1/L2 |
| **mid** | Standard weight |
| **high** (>0.70) | Require dissent check — high coherence + L3–L6 dissent is valid (opposition); high coherence + no dissent → `redundant` family |

**Coherence distance (S5)** prevents matching Lehman (`redundant`, coh 0.74) with random `fragmented` (coh 0.25) when phases differ.

### 6.3 Dissent rules

| Rule | Detail |
|------|--------|
| **D1** | Dissent **set** included in cell key (Tier D) |
| **D2** | Jaccard (S3) weights opposing-pair overlap |
| **D3** | **L3–L6 downweight** in Jaccard (×0.3) — presence alone is not distinctive |
| **D4** | **Distinctive pairs** (L1–L6, L2–L4, L4–L6) full weight |
| **D5** | Empty dissent ≠ "calm" — may be redundant alignment |

### 6.4 Matching scenarios

| Scenario | Behavior |
|----------|----------|
| **E8-like query** | Boost snapshots with L3–L6 dissent **and** fragmented **and** fear+uptrend polarity opposition |
| **Lehman-like** | High coherence, empty dissent, redundant — match cell, not fragmented fear days |
| **False analog warning** | If top analog shares phases but **opposite** dissent signature, show warning banner |

### 6.5 Display: dissent-aware explain

When presenting analogs, auto-append:

> "Matched on phases and **dissent structure** (not just layers). Analog A disagrees on L3–L6; analog B does not — treat B as weaker match."

---

## Work packages (execution outline)

| WP | Task | Output |
|----|------|--------|
| **A0** | Approve this plan | Signed plan |
| **A1** | Atlas spec (cell key, weights, metrics) | `PHASE_4_ATLAS_SPEC.md` |
| **A2** | Precompute index from `system_snapshots` (read-only job) | `data/atlas_index.json` or DB table |
| **A3** | CLI browse commands | `umsm atlas *` |
| **A4** | Episode + analog cards link to `report explain` | Integration |
| **A5** | Usage review validates analog plausibility | Input to A3 |
| **A6** | Static atlas digest (markdown/HTML) | Optional export |

**Layer changes:** None. **Forecasting:** None.

---

## Gates (Phase 4 entry)

| Gate | Requirement |
|------|-------------|
| **G-ATLAS-1** | Mission lock acknowledged — no outcome ranking |
| **G-ATLAS-2** | Stabilization complete (reporting live) |
| **G-ATLAS-3** | Usage review complete OR waived with documented risk |
| **G-ATLAS-4** | Atlas spec weights pre-registered before index build |

---

## Risks

| Risk | Mitigation |
|------|------------|
| Atlas marketed as predictor | UI copy audit; mission lock D5 |
| L3–L6 dissent dominates matches | Downweight; Tier D signature |
| Sparse cells → empty analogs | Fall back to Tier A+B relax |
| Stale macro twins | Staleness penalty; macro_fresh filter |
| Users want returns column | Explicitly prohibited |
| 10k snapshots brute-force slow | Pre-index cells (implementation concern) |

---

## Success criteria

| Criterion | Measure |
|-----------|---------|
| User finds ≥3 plausible analogs for E8 | Usage review extension |
| Episode match lists E3 for 2015-like dates | Spot check |
| Rare flag fires on L1 contraction days | R2 |
| No forecast language in atlas UI | Copy review |
| Builders use atlas weekly | Maintainer adoption |

---

## References

- `docs/UMSM_MISSION_LOCK.md`
- `docs/STABILIZATION_PLAN.md`
- `docs/USAGE_REVIEW_PLAN.md`
- `docs/STALENESS_POLICY.md`
- `docs/episodes/README.md`
- `docs/PHASE_2E_E2_OVERLAP_REPORT.md`
- `docs/PHASE_2E_E2_CRISIS_REPORT.md`
- `docs/PHASE_3_NULL_RESULTS_REVIEW.md`
- `config/layers.yaml` — L5 polarity maps
