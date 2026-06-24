# Phase 2E Plan — System Validation (Pre–Phase 3 Gate)

**Status:** Planning only — no implementation  
**Authority:** `docs/FULL_SYSTEM_REVIEW.md`, `docs/MODEL_INTELLIGENCE_METRICS.md`, `docs/MVE_TO_UMSM_PORT.md`, `docs/ARCHITECTURE.md`  
**Goal:** Validate the six-layer architecture **before** forecasting, learning, trading, or Phase 3 work.

---

## Executive summary

All six layers are active and snapshots build end-to-end. That proves **plumbing**, not **architecture**.

Phase 2E is a **read-only validation program**: measure independence and overlap, replay crisis windows, audit L5 behavior, and confirm MVE parity for ported layers. Output is a single evidence document — `docs/PHASE_2E_VALIDATION_REPORT.md` — with an explicit **accept / reject / conditional** verdict for the Phase 3 gate.

**No new features.** Allowed work: analysis scripts, tests that compare outputs, reports, documentation. Bugfixes only if parity or data integrity failures are found.

**Recommendation:** Run 2E in full before any Phase 3 planning is approved.

---

## Scope

### In scope

| Work package | Deliverable |
|--------------|-------------|
| Layer independence metrics | κ / agreement matrix on encoded phases |
| Layer overlap analysis | Pairwise tables + INDPRO counterfactual narrative |
| Historical crisis reviews | ≥6 pre-registered episode write-ups |
| L5 validation | Distribution audit, sensitivity, meta-layer checklist |
| MVE parity | L1/L2/L6 exact match on fixed dates vs `mve/` |
| Acceptance criteria | Pass/fail table with remediation paths |

### Out of scope

| Excluded | Phase |
|----------|-------|
| Forecast composer | Phase 3+ |
| Recursive learning / edge weight updates | Phase 3+ |
| New ingest series (AAII, COT, NFIB) | Stage 2 per layer |
| Threshold tuning on holdout | Forbidden in 2E |
| Trading, scanning, `umsm forecast` | Never in 2E |
| Modifications to `mve/` | Frozen forever |
| Changes to L1/L2/L3/L4/L6 **logic** unless parity bug | Bugfix only |

---

## Rule V1 (validation discipline)

> **Measure first. Do not tune rules to pass gates.**

| Allowed | Forbidden |
|---------|-----------|
| Pre-registered metrics and dates | Post-hoc threshold changes |
| Descriptive statistics on `layer_states` / snapshots | ML on outcomes |
| Read `mve/data/mve.sqlite` for parity | Write to `mve/` |
| Counterfactual **analysis** (e.g. L5 without L6) in report | Ship counterfactuals to production |
| Document failures honestly | Reframe failure as success |

---

## Work packages

### WP1 — Layer independence

**Question:** Do six layers provide six non-redundant views, or are we labeling the same signal multiple times?

#### 1.1 Metrics (pre-registered)

| Metric | Definition | Window |
|--------|------------|--------|
| **Phase agreement rate** | % days where encoded polarity of layer *i* equals layer *j* | Full history; W365; W90 |
| **Cohen's κ** | Agreement on {-1,0,+1} polarity map (same as L5) | Full history |
| **Same-phase exact match** | % days `phase_i == phase_j` (only where enums overlap semantically — **not** used for gate) | Diagnostic only |
| **Layer independence score** | `1 - mean(|ρ_ij|)` on numeric feature vectors | W90 rolling |

**Numeric feature vector per layer (for ρ only):**

| Layer | Features |
|-------|----------|
| L1 | `confidence`, polarity, staleness_hours |
| L2 | same pattern |
| L3 | same |
| L4 | same |
| L5 | `cross_layer_coherence`, `system_tension_score`, confidence |
| L6 | same as L1–L4 |

Use **polarity encoding from `config/layers.yaml` L5 maps** for κ (do not invent a new encoding).

#### 1.2 Pairs (all unordered upstream pairs)

```
L1-L2, L1-L3, L1-L4, L1-L6,
L2-L3, L2-L4, L2-L6,
L3-L4, L3-L6,
L4-L6
```

L5 excluded from κ matrix (meta-layer). L5 outputs analyzed separately in WP4.

#### 1.3 Independence thresholds (from `MODEL_INTELLIGENCE_METRICS` A4)

| Result | Gate |
|--------|------|
| Any pair \|ρ\| > **0.85** without documented explanation | **Fail** (forecast gate block) |
| Mean \|ρ\| across pairs > **0.65** | **Fail** |
| Mean \|ρ\| **0.50 – 0.65** | **Conditional** — document overlap remediation |
| Mean \|ρ\| **0.15 – 0.50** | **Pass** (acceptable partial overlap) |
| Mean \|ρ\| < **0.15** | **Pass** (unlikely with current design) |

**Pre-explained high-κ pairs (do not auto-fail if confirmed):**

| Pair | Explanation |
|------|-------------|
| L2–L4 | Shared INDPRO (`docs/PHASE_2C`) |
| L3–L6 | Psychology–price feedback (seed graph edge) |

Any **other** pair above 0.85 → unexplained redundancy → **Fail**.

#### 1.4 Deliverable

- Independence matrix (CSV or table in report)
- Narrative: which layers are observatories vs relabels

---

### WP2 — Layer overlap

**Question:** Where does shared data or shared economics collapse layers?

#### 2.1 Structural overlap inventory

| Overlap | Mechanism | Test |
|---------|-----------|------|
| **L2 ↔ L4** | `indprod` observations | κ, polarity agreement; % days L4 `strong` when L2 `expansion` |
| **L3 ↔ L6** | Sentiment vs SPX trend | κ; L5 `L3-L6` dissent rate (baseline: ~90% in W365 per full review) |
| **L1 ↔ L2** | Regime + macro entanglement | κ; regime consistency vs L5 |
| **L2 ↔ L6** | Slowdown + uptrend coexistence | Count days L2 `slowdown` AND L6 `uptrend` |
| **L1 ↔ L6** | Liquidity expansion + price uptrend | Count co-occurrence |

#### 2.2 INDPRO counterfactual (analysis only)

**Not a code change in 2E.** Report section:

- Hypothesis: If INDPRO were removed from L4 (TCU-only), κ(L2,L4) would drop materially.
- Method: Recompute L4 polarity **offline** on sample dates using TCU-only rules (spreadsheet or one-off script output archived in report).
- Decision criterion: If κ remains > 0.70 TCU-only, overlap is not solely INDPRO.

#### 2.3 Overlap acceptance

| Condition | Verdict |
|-----------|---------|
| L2–L4 κ > 0.60 AND INDPRO-only counterfactual κ still > 0.50 | **Conditional** — rename/document L4 as activity; accept overlap |
| L2–L4 κ > 0.85 | **Fail** unless architecture revision planned (not in 2E) |
| L3–L6 high dissent **and** low κ | **Pass** — layers disagree (opposition ≠ redundancy) |
| L3–L6 high κ **and** high agreement | **Fail** — psychology echoes price |

#### 2.4 Deliverable

- Overlap heatmap (κ or agreement %)
- Co-occurrence tables for key phase combinations
- INDPRO counterfactual memo subsection

---

### WP3 — Historical crisis reviews

**Question:** On known stress episodes, do layer states tell a **plausible** system story?

#### 3.1 Pre-registered episodes (minimum 6)

| ID | Anchor date(s) | Window | Primary question |
|----|----------------|--------|------------------|
| **E1** | 2008-09-15 / 2008-10-10 | ±30d | Credit stress + macro contraction visible? L1 contraction? |
| **E2** | 2011-08-08 | ±30d | L1 late_cycle? L6 non-uptrend? |
| **E3** | 2015-08-24 | ±30d | China/oil scare — L3 caution/fear? L6 breakdown? |
| **E4** | 2018-12-24 | ±30d | Fed/policy — L1 late_cycle? L6 downtrend? |
| **E5** | 2020-03-16 / 2020-03-23 | ±30d | Dislocation — L2 contraction? L5 transitioning? Multi-flip? |
| **E6** | 2022-06-16 | ±60d | Inflation slowdown rule — L2 slowdown vs L6? |
| **E7** | 2023-03-10 (SVB) | ±14d | L1 late_cycle/contraction? (optional 7th) |
| **E8** | 2026-06-24 | 1d | Latest — fear + uptrend split (sanity) |

Use `umsm report date YYYY-MM-DD` after snapshots built; extract all six layer phases + L5 dissent + regime.

#### 3.2 Episode scoring rubric (qualitative)

Each episode rated **Plausible / Mixed / Implausible** per layer:

| Rating | Meaning |
|--------|---------|
| **Plausible** | Phase matches reasonable economic narrative for window |
| **Mixed** | Partially right or stale monthly data obscures |
| **Implausible** | Clearly wrong vs public record (e.g. L1 `expansion` through Lehman without qualification) |

**Episode pass:** ≥5/6 episodes **Plausible or Mixed** system-wide (no more than 1 **Implausible** episode aggregate).

**Episode fail:** ≥2 episodes **Implausible**, OR any episode where L1 `expansion` and L2 `contraction` and L6 `downtrend` during known crisis with **no** L5 fragmentation/dissent.

#### 3.3 Known risk areas (from `EPISODE_ANALYSIS.md`)

- L1 contraction sparse in full history (0.5% of days) — **do not fail 2E solely because 2008 L1 phase is not `contraction`** if HY/NFCI rules and data coverage explain it; document instead.
- Monthly staleness on daily calendar — rate **Mixed** not **Implausible** when monthly series lag.

#### 3.4 Deliverable

- One subsection per episode in validation report
- Summary table: episode × layer ratings

---

### WP4 — L5 validation

**Question:** Is L5 a useful meta-layer, or a mislabeled sentiment-vs-price indicator?

#### 4.1 Distribution audit (full history)

| Statistic | Baseline (from full review) | Review in 2E |
|-----------|----------------------------|--------------|
| `quantitative_phase` shares | fragmented 34.8%, redundant 32.8%, aligned 3.5% | Confirm + interpret |
| Mean `cross_layer_coherence` (365d) | 0.258 | Acceptable if documented |
| `L3-L6` dissent rate (365d) | 90.1% | Structural or bug? |
| L5 confidence mean | Low when macro stale | Expected? |

#### 4.2 Meta-layer checklist (must all pass)

| # | Check |
|---|-------|
| L5-1 | `rule_l5a == layer_states_only` on 100% of rows |
| L5-2 | No `observations` reads in estimator (source audit) |
| L5-3 | `dissent_map` length == count of `dissent_pairs` in L5 state on sample snapshots |
| L5-4 | `quantitative_phase` never correlates > 0.9 with L6 phase alone (no L5 = L6 proxy) |
| L5-5 | Redundancy flags fire on L2–L4 when κ high (sanity) |

#### 4.3 Sensitivity analysis (offline)

| Scenario | Purpose |
|----------|---------|
| **S1: L5 without L6** | Recompute coherence/dissent excluding L6 from polarity vote |
| **S2: L5 without L3** | Isolate price-only integration |
| **S3: Neutral = exclude** | Alternative neutral handling vs half-weight |

Report **delta** on phase shares and mean coherence. **No production change.**

**S1 pass criterion:** If excluding L6 drops `fragmented` share by > 20pp, L5 is **L6-dominated** → **Conditional** (document; consider Phase 3 gate on L6 weight in L5).

#### 4.4 L5 acceptance

| Condition | Verdict |
|-----------|---------|
| All meta-layer checks pass | Required for Pass |
| `aligned` < 5% and coherence mean < 0.35 | **Conditional** — not auto-fail if episodes plausible |
| L5 correlates with L6 > 0.9 | **Fail** |
| S1 shows L6 dominance | **Conditional** |

#### 4.5 Deliverable

- L5 validation section + sensitivity tables
- Explicit statement: L5 is / is not fit for Phase 3 composer input

---

### WP5 — MVE parity testing

**Question:** Did the port break frozen MVE 1.3 logic for L1, L2, L6?

#### 5.1 Scope

| Layer | Parity required | Source |
|-------|-----------------|--------|
| L1 | **Exact** phase match | `mve/states.py` / `mve/data/mve.sqlite` `daily_states` |
| L2 | **Exact** | same |
| L6 | **Exact** | same |
| L3, L4, L5 | **N/A** | Not in MVE |

#### 5.2 Pre-registered parity dates (minimum 10)

Spread across regimes; include at least one pre-2000, one crisis, one recent:

```
1987-10-19, 1998-10-08, 2008-10-10, 2009-03-09,
2011-08-08, 2015-08-24, 2018-12-24, 2020-03-23,
2022-06-16, 2026-06-24
```

#### 5.3 Comparison protocol

1. For each date `as_of`, read UMSM `layer_states` phase + confidence for L1/L2/L6.
2. Read MVE `daily_states` (or re-run `mve` states on same date if DB row missing).
3. Compare `phase` — **must match exactly**.
4. Compare `confidence` — tolerance **±0.001** (float JSON).
5. Document ingest differences (UMSM FRED CSV vs MVE ingest) if phase matches but inputs differ.

#### 5.4 Parity outcomes

| Outcome | Action |
|---------|--------|
| 10/10 exact phase match | **Pass** |
| 1 mismatch | **Block** — bugfix allowed in UMSM port only |
| Systematic mismatch | **Fail** — stop Phase 3; root-cause port |

#### 5.5 Deliverable

- Parity table: date × layer × UMSM vs MVE
- Sign-off line: "L1/L2/L6 port faithful to MVE 1.3"

---

## WP6 — Acceptance / rejection criteria

### 6.1 Gate matrix

| Gate | Pass | Conditional | Fail |
|------|------|-------------|------|
| **G1 Independence** | No unexplained \|ρ\| > 0.85; mean \|ρ\| ≤ 0.65 | Mean \|ρ\| 0.50–0.65 OR explained L2–L4 overlap only | Unexplained pair \|ρ\| > 0.85 OR mean \|ρ\| > 0.65 |
| **G2 Overlap** | L3–L6 opposition documented; INDPRO counterfactual done | L2–L4 κ > 0.60 accepted with doc fix | L3–L6 κ high with agreement (echo) |
| **G3 Episodes** | ≥5/6 plausible/mixed | 4/6 plausible | ≥2 implausible |
| **G4 L5** | Meta checks pass; not L6 proxy | L6 dominance in S1 | L5 = L6 echo OR rule violation |
| **G5 MVE parity** | 10/10 exact L1/L2/L6 phases | — (no conditional) | Any mismatch |
| **G6 Price rule** | `is_price_series` only L6; L5 no observations | VIX context documented | OHLCV outside L6 |
| **G7 Process** | No threshold tuning in 2E | — | Rules changed to pass gates |

### 6.2 Overall verdict

| Verdict | Conditions |
|---------|------------|
| **ACCEPT** | G5 **Pass** AND G7 **Pass** AND (G1–G4, G6 all **Pass** OR at most one **Conditional** with documented remediation) |
| **CONDITIONAL ACCEPT** | G5 Pass; up to **two** Conditional gates; remediation plan written; Phase 3 limited to **state diagnostics only** (no SPX forecast) |
| **REJECT** | G5 Fail OR any G Fail without remediation OR >2 Conditional OR G7 Fail |

### 6.3 Remediation paths (if Conditional)

| Issue | Remediation (doc / Phase 2F — not 2E code) |
|-------|---------------------------------------------|
| L2–L4 overlap | Rename L4 field; doc INDPRO; defer TCU-only experiment |
| L3–L6 perpetual dissent | Document as structural; do not use L5 alone as risk signal |
| L1 contraction sparse | Episode caveats; defer L1 rule review to separate gated change |
| L5 L6 dominance | Report S1; cap L6 weight in L5 in future **versioned** estimator |
| Monthly staleness | Forward-fill policy or macro snapshot cadence study |

### 6.4 Explicit rejections (stop Phase 3)

- MVE parity failure (port bug or data drift)
- L5 reads observations or emits trade signals
- Mean layer ρ > 0.65 with no explanatory overlap docs
- Threshold retuning during 2E to pass episodes

---

## Execution plan (no code in planning PR)

| Step | Task | Output |
|------|------|--------|
| **E0** | Approve this plan + freeze dates/metrics | Plan signed |
| **E1** | Export/analysis: independence + overlap matrices | Tables |
| **E2** | Episode reviews (E1–E8) | Narratives |
| **E3** | L5 audit + S1–S3 sensitivity | Tables |
| **E4** | MVE parity run (10 dates) | Parity table |
| **E5** | Compile `PHASE_2E_VALIDATION_REPORT.md` | Verdict |
| **E6** | Gate review → ACCEPT / CONDITIONAL / REJECT | `PHASE_2E_STATUS.md` |

**Allowed implementation in E1–E4:** Read-only scripts under `scripts/validation/` or `tests/test_mve_parity.py` — **not** layer logic changes.

---

## Deliverables

| Document | Purpose |
|----------|---------|
| `docs/PHASE_2E_VALIDATION_PLAN.md` | This plan |
| `docs/PHASE_2E_VALIDATION_REPORT.md` | Evidence + gate results (created in E5) |
| `docs/PHASE_2E_STATUS.md` | Tracker (created at E0) |

---

## Relationship to Phase 3

Phase 3 (**Forecast composer**, state-transition focus) opens **only** on **ACCEPT** or **CONDITIONAL ACCEPT** with signed remediation.

Phase 3 **must not** include on day one:

- SPX direction as primary success metric
- Interaction weight learning
- Buy-and-hold benchmark as gate

---

## References

- `docs/FULL_SYSTEM_REVIEW.md` — baseline findings and recommended 2E scope
- `docs/MODEL_INTELLIGENCE_METRICS.md` — A2 coherence, A4 independence thresholds
- `docs/MVE_TO_UMSM_PORT.md` — parity expectation
- `docs/EPISODE_ANALYSIS.md` — L1 episode instrumentation caveats
- `docs/PHASE_1_REVIEW.md` — anti-scanner gates
- `docs/PHASE_2D_L5_QUANT_RELATIONSHIPS_PLAN.md` — L5 design intent
- `config/layers.yaml` — polarity maps for κ
- `data/umsm.sqlite` — validation data source
- `mve/data/mve.sqlite` — parity reference (read-only)
