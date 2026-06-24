# Phase 3 Plan — Forecast Skill Testing

**Status:** Planning only — no implementation  
**Authority:** `docs/PHASE_2E_FINAL_ADJUDICATION.md`, `docs/ARCHITECTURE.md`, `docs/MODEL_INTELLIGENCE_METRICS.md`, `docs/PHASE_1_REVIEW.md`  
**Prerequisite:** Phase 2E **CONDITIONAL ACCEPT** (G4 remediation acknowledged; G5 administrative gap documented)

---

## Executive summary

Phase 3 asks one question:

> **Do UMSM market-state snapshots contain useful forward-looking information about future market outcomes — beyond persistence, chance, and simple baselines?**

This is **not** a trading phase. It is a **read-only skill measurement program** on frozen snapshots and observed outcomes. No layer logic changes. No `mve/` modifications. No forecast composer in production until skill gates are defined and the smallest experiment passes planning review.

**Core deliverable:** `docs/PHASE_3_FORECAST_SKILL_REPORT.md` (created after execution, not in this plan).

---

## Relationship to Phase 2E

| 2E finding | Phase 3 implication |
|------------|---------------------|
| G4 CONDITIONAL — L5 low `aligned` share (3.5%), high fragmentation | Do not treat L5 coherence alone as a risk signal; test whether **multi-layer snapshot** jointly adds skill |
| L3–L6 structural dissent (~90% W365) | Expect L6-only baselines to be strong; bar for "information gain" is **beat L6-only**, not beat random |
| G3 episodes plausible | States are narratively coherent; Phase 3 tests **predictive** not **plausible** |
| Snapshots on daily calendar with monthly staleness | Walk-forward must respect **release lag**; staleness is a feature, not noise to hide |

Phase 2E adjudication limits initial Phase 3 to **state diagnostics and skill measurement**. SPX direction as a **primary success metric** or tradeable signal remains out of scope.

---

## 1. What Phase 3 is allowed to test

Phase 3 measures whether **SystemSnapshot** at time *t* improves prediction of **pre-registered outcomes** at *t + H* relative to baselines.

### 1.1 Forecast skill

- **Definition:** Out-of-sample improvement in proper scoring rules (Brier, log loss, calibration error) vs persistence and simpler baselines on the same target and horizon.
- **Allowed:** Point and probabilistic forecasts derived **only** from snapshot fields available at *t* (layer phases, confidences, L5 coherence, dissent_map, regime_code, staleness).
- **Not allowed:** Fitting layer rules, thresholds, or ingest to maximize skill scores.

### 1.2 Lead/lag relationships

- **Definition:** Does state at *t* predict outcome at *t + H* for pre-registered *H* (e.g., 5, 21, 63 trading days)?
- **Allowed:** Cross-correlation and event-study tables: layer phase flips → subsequent layer or market outcomes; **no causal claims** without holdout confirmation.
- **Method:** Pre-register horizons; report multiple-comparison caveat if testing many *H*.

### 1.3 Information gain

- **Definition:** Incremental skill from full snapshot (L1–L6 + L5 meta) over **L6-only** and **persistence** on the same target.
- **Metric examples:**
  - ΔBrier = Brier(baseline) − Brier(snapshot model)
  - Δlog loss (multiclass phase targets)
  - Skill score: 1 − Brier_model / Brier_persistence (only when persistence Brier > 0)
- **Gate question:** Do non-price layers (L1–L5) add measurable information about **domain outcomes** after controlling for L6?

### 1.4 State-dependent outcomes

- **Definition:** Conditional distributions of future outcomes given snapshot regime, dissent level, or layer phase combinations.
- **Allowed:** Stratified tables (e.g., L5 `fragmented` vs `redundant` → forward L6 transition rate; high dissent → forward vol regime).
- **Purpose:** Describe **where** snapshots carry information, not optimize entries/exits.

### 1.5 Allowed artifacts (execution phase, not now)

| Artifact | Purpose |
|----------|---------|
| `scripts/skill/` or `scripts/validation/p3_*.py` | Read-only analysis on `umsm.sqlite` |
| Holdout fold definitions (JSON) | Frozen before any skill run |
| Skill report tables | Evidence for Phase 3 gate |

---

## 2. What Phase 3 is NOT allowed to do

| Forbidden | Rationale |
|-----------|-----------|
| **Trading bot** | Phase 7 downstream at earliest; skill ≠ execution |
| **Trade signals** | No buy/sell, long/short, position sizing |
| **Execution** | No broker, order, or portfolio simulation |
| **Optimization for profit** | No Sharpe, P&L, win rate, or return maximization as objective |
| **Rule tuning to pass tests** | Same discipline as 2E Rule V1 — measure first |
| **Changes to layer logic / thresholds** | Estimators frozen at 2D versions unless separate gated bugfix |
| **Writes to `mve/`** | Frozen reference forever |
| **Interaction weight learning** | Deferred until skill framework proves signal exists |
| **`umsm forecast` CLI as default product** | Snapshot remains primary artifact per ARCHITECTURE §1.1 |
| **SPX direction as primary gate** | PHASE_1_REVIEW §6.1 — domain/state targets first |

**Explicit boundary:** Using SPX-derived **outcomes** (drawdown, vol regime) as **evaluation targets** is allowed. Using SPX **direction** as the **only** or **primary pass criterion** is not allowed in Phase 3.

---

## 3. Candidate forecast targets

Targets must be **observable at t + H** from data already in or derivable from `umsm.sqlite` / `observations` **without lookahead** (release_date ≤ t for predictors; outcome computed from prices/releases known by t + H).

### 3.1 Priority tiers

| Tier | Target | Type | Rationale |
|------|--------|------|-----------|
| **P0** | Future **L6 phase** (uptrend / range / downtrend) | Multiclass | Domain-native; tests technical-state persistence vs transition |
| **P0** | Future **layer phase transition** (any L1–L6 flip within H) | Binary / event | Core "system-loop" question per ARCHITECTURE |
| **P1** | Future **volatility regime** (e.g., VIX 21d realized vol quintile or VIXCLS level bucket) | Ordinal / binary | Market stress; uses `vix_context` / SPX — **outcome only** |
| **P1** | Future **drawdown risk** (max drawdown from SPX over H exceeds pre-registered threshold) | Binary | Stress outcome; not a trade rule |
| **P2** | Future **market stress composite** (e.g., L1 `late_cycle`/`contraction` **or** credit_stress spike) | Binary | Aligns with L1 domain |
| **P2** | Future **L5 quantitative_phase** | Multiclass | Meta-layer transition; watch L6 proxy risk (2E G4) |
| **P3** | Future **regime_code** transition | Multiclass | L1+L2 classifier output; lower frequency |

### 3.2 Target definitions (pre-registration required before run)

| Target | Example operational definition | Horizons H (trading days) |
|--------|-------------------------------|---------------------------|
| L6 phase | Phase from `layer_states` on date t+H | 5, 21, 63 |
| L6 transition | 1 if phase(t) ≠ phase(t+H), else 0 | 5, 21 |
| Layer k transition | 1 if phase_k(t) ≠ phase_k(t+H) | 21, 63 |
| Vol regime | Realized vol(SPX, H) vs full-sample quintile breakpoints fit **in-sample fold only** | 21, 63 |
| Drawdown risk | max_drawdown(SPX, t+1..t+H) > 5% (threshold frozen) | 21, 63 |
| Market stress | NFCI or credit_stress observation at t+H in top quintile vs t | 21 |

**Rule:** Quintiles, thresholds, and horizons are **frozen in a target manifest** before the first walk-forward fold is scored.

### 3.3 Excluded as primary targets (Phase 3)

| Target | Why excluded |
|--------|--------------|
| SPX sign return (up/down) | PHASE_1_REVIEW — collapses to ensemble forecaster |
| Next-day SPX return magnitude | Trading-adjacent; no added system insight |
| Buy-and-hold benchmark | PHASE_1_REVIEW §6.2 — not a system baseline |

---

## 4. Baselines

Every skill metric is reported **vs baseline**. The snapshot model must beat the relevant baseline on **out-of-sample** folds to claim information gain.

| Baseline | Definition | Role |
|----------|------------|------|
| **Persistence** | Predict outcome = current state (phase at t for phase targets; stress flag at t for stress targets) | **Minimum bar** — must beat to claim skill |
| **Random** | Uniform over valid outcome classes (or base rate for binary) | Sanity check only |
| **L6-only** | Predictors restricted to L6 phase, L6 confidence, L6 staleness | Tests whether other layers add information beyond price layer |
| **Simple trend** | L6 phase momentum: predict next L6 phase = f(last N days of L6 phases) with N fixed (e.g., 10); or for vol/drawdown: trailing H₀ vol/drawdown persistence | Strong naive competitor for technical/stress targets |

### 4.1 Baseline hierarchy (interpretation)

```
random < persistence < simple trend ≈ L6-only  →  snapshot model must beat persistence AND L6-only on ≥1 P0 target to pass Phase 3 gate
```

Beating random alone is **insufficient** (MODEL_INTELLIGENCE_METRICS §2.3).

### 4.2 Snapshot model (test arm)

**Phase 3 test arm is not a production forecast composer.** Pre-registered options (choose one for P3-E0):

| Model class | Description | Complexity |
|-------------|-------------|------------|
| **M1: Stratified frequencies** | Train-fold conditional outcome rates given snapshot tuple (regime, L5 phase, L6 phase) | Lowest |
| **M2: Multinomial logit** | Linear model on one-hot encoded layer phases + L5 coherence + dissent count | Low |
| **M3: Interaction graph seed** | Hypothesis matrix weights frozen; no learning | Diagnostic only |

**Default for smallest experiment:** M1 or M2 — no recursive learner, no edge weight updates.

---

## 5. Pass/fail standards

### 5.1 Validation protocol (mandatory)

| Rule | Requirement |
|------|-------------|
| **Out-of-sample only** | No skill metric on train fold counts toward pass |
| **Walk-forward** | Minimum 5 expanding or rolling folds; train ≥ 5 years, test ≥ 1 year per fold |
| **Embargo** | Gap ≥ max(H) between train end and test start to reduce overlap leakage |
| **Predictor cutoff** | Only observations with `release_date ≤ t` and snapshot `as_of = t` |
| **Outcome cutoff** | Outcomes computed from data available at t + H (calendar) |

### 5.2 Metrics (per target × horizon × fold)

| Metric | Use |
|--------|-----|
| **Brier score** | Binary and multiclass (one-vs-rest) probabilistic forecasts |
| **Log loss** | Multiclass phase targets |
| **Calibration error** | Decile bins of stated probabilities (MODEL_INTELLIGENCE B2) |
| **Accuracy** | Reported but **not sufficient alone** — always paired with proper scores |
| **Δ vs persistence** | Primary skill indicator |
| **Δ vs L6-only** | Information gain indicator |

### 5.3 Phase 3 skill gates (proposed)

| Gate | Pass | Conditional | Fail |
|------|------|-------------|------|
| **S1 Persistence** | OOS Brier (or log loss) beats persistence on **≥1 P0 target** at **≥1 horizon** in **≥3/5 folds** | Beats persistence in 2/5 folds only | Never beats persistence OOS |
| **S2 L6-only** | Beats L6-only on same target/horizon in **≥3/5 folds** | Beats L6-only in 2/5 folds | L6-only wins all folds on all P0 targets |
| **S3 Calibration** | Mean calibration error < 0.15 OOS on probabilistic forecasts | 0.15–0.20 | > 0.20 sustained |
| **S4 No lookahead** | Independent audit: zero predictor rows with `release_date > t` | — | Any lookahead detected |
| **S5 Process** | No layer/mve changes during skill run | — | Tuning to pass |

### 5.4 Overall Phase 3 skill verdict

| Verdict | Conditions |
|---------|------------|
| **SKILL CONFIRMED** | S1 Pass AND S2 Pass AND S4 Pass AND S5 Pass |
| **SKILL CONDITIONAL** | S1 Pass; S2 Conditional; S3 Conditional; remediation = document which layers/horizons carry signal |
| **NO SKILL** | S1 Fail OR S2 Fail on all P0 targets |

**SKILL CONFIRMED** unlocks planning for a **forecast composer** (separate gated implementation). It does **not** unlock trading.

### 5.5 Windows (aligned with MODEL_INTELLIGENCE_METRICS)

| Window | Use |
|--------|-----|
| W30 | Monitoring only — noisy |
| W90 | Trend / early alert |
| W200 | Gate decisions |

---

## 6. Risks

| Risk | Description | Mitigation |
|------|-------------|------------|
| **Overfitting** | M2 logit or many snapshot tuples overfit sparse cells | Walk-forward; minimum cell count in M1; penalize complex models; pre-register one primary target for gate |
| **Lookahead bias** | Monthly series visible at t before public release | Enforce `release_date ≤ t` on all features; S4 audit |
| **Data revisions** | FRED revised CPI, INDPRO | Freeze observation vintages for skill run or document revision policy; do not mix revised and unrevised |
| **Survivorship in targets** | SPX series uninterrupted | Document; crisis gaps are features not bugs |
| **Multiple testing** | Many targets × horizons × folds | Pre-register **one primary gate target** (P3-E0); others exploratory |
| **L6 dominance** | Non-price layers add no skill (2E G4 concern) | L6-only baseline required; failure is a **valid result** |
| **Stale macro features** | L2/L4 unchanged 60d → inflated persistence | Include staleness_hours in model; stratify by staleness |
| **Trading creep** | Drawdown/vol targets invite P&L framing | No returns, no positions; report Brier/calibration only |
| **Layer rule drift** | Changing estimators mid-skill run | Freeze versions from Appendix A (FULL_SYSTEM_REVIEW) |
| **MVE confusion** | Using mve for skill labels | UMSM `umsm.sqlite` only; `mve/` read-only for parity reference |

---

## 7. Recommended smallest Phase 3 experiment (P3-E0)

**Name:** Walk-forward L6 phase transition skill  
**Purpose:** Answer the narrowest form of the core question — does the **full snapshot** predict future **technical state change** better than persistence and L6-only history?

### 7.1 Specification

| Field | Value |
|-------|-------|
| **Primary target** | `L6_transition` — binary: 1 if L6 phase at t+H ≠ L6 phase at t |
| **Horizon H** | **21** trading days (single horizon for gate; 5 and 63 exploratory) |
| **Predictors (test arm M2)** | One-hot L1–L5 phases, L6 phase, L5 `cross_layer_coherence`, `len(dissent_map)`, `regime_code`, max upstream `staleness_hours` |
| **Baselines** | Persistence (no transition), Random (base rate), L6-only (L6 phase + confidence), Simple trend (L6 flipped in last 10d → predict flip) |
| **Data** | `layer_states` + `system_snapshots` 1986–2025 (exclude last fold for true OOS) |
| **Validation** | 5-fold walk-forward, expanding train, 1-year test, H-day embargo |
| **Primary metric** | Brier score on P(L6_transition=1) |
| **Pass (P3-E0)** | Beat persistence AND L6-only in **≥3/5 folds** |

### 7.2 Why this experiment first

1. **Domain-aligned** — L6 phase is a layer state, not a trade signal.  
2. **Tests information gain** — L6-only baseline directly addresses "are other layers redundant with price?"  
3. **Uses existing snapshots** — no new ingest, no layer changes, no `mve/` writes.  
4. **Low implementation surface** — binary target, single horizon, one scoring rule.  
5. **Honest failure mode** — if L6-only wins, document NO SKILL for transition prediction; do not tune layers.

### 7.3 Secondary experiments (after P3-E0, not gating)

| ID | Target | Notes |
|----|--------|-------|
| P3-E1 | L6 phase multiclass at H=21 | Harder; run only if P3-E0 shows signal |
| P3-E2 | Drawdown risk > 5% / 21d | Stress outcome; report vs vol persistence baseline |
| P3-E3 | L2 phase transition | Macro loop; monthly staleness caveat |

### 7.4 Explicit non-goals of P3-E0

- No composite SPX forecast  
- No interaction weight updates  
- No CLI `umsm forecast`  
- No profit or Sharpe reporting  

---

## Execution roadmap (planning → implementation)

| Step | Task | Output | Layer/mve changes |
|------|------|--------|-------------------|
| **P3-0** | Approve this plan + freeze P3-E0 manifest | Signed plan | None |
| **P3-1** | Close G5 admin gap (MVE date or parity list) | Ops note | None |
| **P3-2** | Write target/baseline/fold manifest JSON | `docs/phase3_manifests/p3_e0.json` | None |
| **P3-3** | Implement read-only skill script | `scripts/skill/p3_e0_l6_transition.py` | None |
| **P3-4** | Run walk-forward; archive artifacts | `docs/validation_artifacts/p3/` | None |
| **P3-5** | Compile skill report + gate verdict | `docs/PHASE_3_FORECAST_SKILL_REPORT.md` | None |
| **P3-6** | If SKILL CONFIRMED → plan forecast composer | Separate plan doc | Gated |

---

## G4 remediation acknowledgment (required)

From Phase 2E G4 CONDITIONAL:

- L5 `aligned` share is structurally low; do not use L5 phase alone as bullish/bearish signal.  
- L3–L6 dissent is structural; high dissent is not automatically "risk off."  
- In P3-E0, L5 enters only as coherence + dissent **count**, not as a directional vote.

---

## References

- `docs/PHASE_2E_FINAL_ADJUDICATION.md` — Phase 3 entry gate  
- `docs/PHASE_2E_VALIDATION_PLAN.md` — what Phase 3 must not repeat from 2E  
- `docs/ARCHITECTURE.md` — snapshot-first, system-loop priority  
- `docs/MODEL_INTELLIGENCE_METRICS.md` — baselines, Brier, windows  
- `docs/PHASE_1_REVIEW.md` — anti-trading-system gates  
- `docs/FULL_SYSTEM_REVIEW.md` — §9.6, Phase 3 defer list  
- `config/layers.yaml` — phase enums for targets  
- `data/umsm.sqlite` — sole live skill data source
