# P3-E0 Report — L6 Phase Transition Skill

**Experiment:** P3-E0 (walk-forward L6 transition at H=21)  
**Date:** P3-E0 execution  
**Authority:** `docs/PHASE_3_FORECAST_SKILL_PLAN.md` §7  
**Manifest:** `docs/phase3_manifests/p3_e0.json`  
**Artifact:** `docs/validation_artifacts/p3/p3_e0_l6_transition.json`  
**Script:** `scripts/skill/p3_e0_l6_transition.py`, `scripts/skill/run_p3_e0.py`

**Method:** Measure only — no trading, no P&L, no optimization, no layer/rule/`mve/` changes.

---

## Verdict

# NO SKILL DETECTED

The full-snapshot model does **not** beat the L6-only baseline in any of five out-of-sample folds. Pre-registered gate requires beating **both** persistence and L6-only in **≥3/5** folds.

---

## Core question

> Do UMSM snapshots contain information about future L6 phase transitions beyond persistence and L6-only baselines?

**Answer (P3-E0):** **No.** Non-price layers do not add measurable out-of-sample skill for 21-day L6 transition prediction. L6-only features dominate the full snapshot on every test year.

---

## Specification

| Field | Value |
|-------|-------|
| **Target** | `L6_transition` — 1 if L6 phase at *t+21* ≠ L6 phase at *t* |
| **Horizon H** | 21 trading days |
| **Embargo** | 21 trading days between train end and test start |
| **Data** | `data/umsm.sqlite` through 2025-12-01 (excludes 2026 per manifest) |
| **Rows** | 10,068 labeled days |
| **Overall transition rate** | 22.07% |
| **Folds** | 5 expanding train, 1-year test (1996, 2001, 2006, 2011, 2016) |
| **Min train** | ≥5 years (~2,507+ days) |

### Models (frozen — no tuning)

| Model | Definition |
|-------|------------|
| **Persistence** | P(transition) = 0 — predict phase unchanged |
| **L6-only** | L2-regularized logistic: L6 phase one-hot + L6 confidence + L6 flip in prior 10d |
| **Full snapshot** | L2-regularized logistic: L1–L6 phase one-hot + L5 coherence + dissent count + regime + scaled max staleness |

### Metrics

- **Brier score** (primary gate metric) — lower is better  
- **Calibration error** — mean \|actual frequency − bin midpoint\| across deciles (MODEL_INTELLIGENCE B2)

---

## Gate results

| Criterion | Required | Result |
|-----------|----------|--------|
| Full snapshot beats persistence (OOS Brier) | ≥3/5 folds | **3/5** |
| Full snapshot beats L6-only (OOS Brier) | ≥3/5 folds | **0/5** |
| **P3-E0 skill gate** | Both above | **FAIL** |

---

## Fold-by-fold results

| Test year | Train n | Test n | Event rate | Brier persistence | Brier L6-only | Brier full | Full beats persist? | Full beats L6? |
|-----------|---------|--------|------------|-------------------|---------------|------------|---------------------|----------------|
| 1996 | 2,507 | 255 | 14.1% | 0.1412 | **0.0792** | 0.0869 | Yes | No |
| 2001 | 3,772 | 250 | 8.8% | **0.0880** | 0.1226 | 0.1440 | No | No |
| 2006 | 5,030 | 251 | 16.7% | **0.1673** | **0.1637** | 0.1940 | No | No |
| 2011 | 6,292 | 252 | 33.7% | 0.3373 | **0.2074** | 0.2081 | Yes | No |
| 2016 | 7,553 | 252 | 24.6% | 0.2460 | **0.1490** | 0.1549 | Yes | No |

**Mean OOS Brier (across folds):**

| Model | Mean Brier | Mean calibration error |
|-------|------------|------------------------|
| Persistence | 0.1960 | 0.1460 |
| **L6-only** | **0.1444** | 0.2299 |
| Full snapshot | 0.1576 | 0.2995 |

L6-only achieves the lowest mean Brier. Full snapshot sits between L6-only and persistence — it beats naive persistence on average but **never** beats L6-only in any fold.

---

## Interpretation

### What worked

- **L6-only** carries real signal for transition risk in several folds (1996, 2011, 2016 vs persistence).
- Full snapshot adds value over persistence in 3/5 folds — macro/psychology/L5 context sometimes improves on “never transition” but not reliably.

### What failed

- **Information gain from non-price layers is not detected.** Adding L1–L5, L5 coherence, dissent, regime, and staleness does not improve OOS Brier vs L6-only in any test year.
- Full snapshot is **poorly calibrated** (mean calibration error 0.30 vs 0.15 for persistence). Probabilities are not honest — expected under a high-dimensional logistic with sparse transitions and no probability calibration step (calibration was not tuned per Rule V1).

### Consistency with Phase 2E

- **G4 (L5 low alignment):** L5 meta fields did not rescue transition prediction.  
- **L3–L6 structural dissent:** Price layer already encodes much of what matters for L6 phase flips; other layers add noise OOS.

### Honest failure mode (per plan)

This is a **valid negative result**. Do not tune layer rules to pass P3-E0. Document and gate forecast composer work accordingly.

---

## Calibration notes

| Model | Typical pattern |
|-------|-----------------|
| Persistence | Well-calibrated at p=0 when event rate is low; poor when event rate high (2006, 2011, 2016) |
| L6-only | Moderate calibration; best Brier in most folds |
| Full snapshot | Over-dispersed probabilities in several folds (2011 exception) |

Calibration failure alone is not the gate; Brier vs L6-only is. Full snapshot fails the skill gate on discrimination, not calibration alone.

---

## Process compliance

| Rule | Status |
|------|--------|
| No trading / P&L | ✓ |
| No optimization for profit | ✓ |
| No layer logic changes | ✓ |
| No `mve/` changes | ✓ |
| Out-of-sample walk-forward only | ✓ |
| Pre-registered manifest | ✓ |

---

## Implications for Phase 3

| Item | Recommendation |
|------|----------------|
| **Forecast composer** | **Do not open** on L6 transition target without new evidence |
| **P3-E1** (L6 phase multiclass) | **Defer** — unlikely to succeed if binary transition shows no incremental skill |
| **P3-E2** (drawdown / stress) | May still be worth testing — different target; not implied by P3-E0 |
| **L6-only dominance** | Document as empirical finding; aligns with 2E overlap analysis |

---

## Reproduce

```powershell
python scripts/skill/run_p3_e0.py
```

---

## References

- `docs/PHASE_3_FORECAST_SKILL_PLAN.md`
- `docs/PHASE_2E_FINAL_ADJUDICATION.md`
- `docs/validation_artifacts/p3/p3_e0_l6_transition.json`
- `docs/phase3_manifests/p3_e0.json`
