# P3-E1 Report — Credit-to-Macro Skill (L1 → L2)

**Experiment:** P3-E1 (L1 credit → L2 macro deterioration)  
**Authority:** `docs/P3_E1_CREDIT_TO_MACRO_PLAN.md`  
**Manifest:** `docs/phase3_manifests/p3_e1.json`  
**Artifact:** `docs/validation_artifacts/p3/p3_e1_credit_to_macro.json`  
**Script:** `scripts/skill/p3_e1_credit_to_macro.py`, `scripts/skill/run_p3_e1.py`

**Method:** Measure only — no trading, no P&L, no optimization, no layer/rule/`mve/` changes.

---

## Verdict

# NO SKILL DETECTED

L1-only does **not** beat L2-only on out-of-sample Brier in **any** of five walk-forward folds (0/5). Pre-registered gate **E1-S2** fails. **E1-S1** passes (4/5 vs persistence) but is insufficient alone.

No remediation applied.

---

## Core question

> Do L1 credit conditions at time *t* improve prediction of future L2 macro deterioration beyond persistence and simple baselines?

**Answer (P3-E1):** **No.** Current L2 state (L2-only model) dominates L1 credit state for predicting L2 deterioration within one quarter. Credit conditions do not add measurable incremental OOS skill beyond what current macro phase already encodes.

---

## Specification

| Field | Value |
|-------|-------|
| **Target** | `L2_deterioration` — ordinal(L2) worsens ≥1 step within horizon |
| **L2 ordinal** | expansion=0, slowdown=1, contraction=2 |
| **Primary horizon (H1)** | **3 months** (month-end hops) |
| **Exploratory horizon (H2)** | 6 months |
| **Sample** | Month-end trading dates only |
| **Month-end rows** | 480 (1986-01-31 … 2025-12-31) |
| **Labeled H1 rows** | 477 |
| **Overall H1 deterioration rate** | 19.92% |
| **Folds** | 5 expanding train, 1-year test (1996, 2001, 2006, 2011, 2016) |
| **Embargo** | 3 months before each test year |
| **Min train** | ≥60 month-ends |

### Models (frozen)

| Model | Definition |
|-------|------------|
| **Persistence (B0)** | P(deterioration) = 0 |
| **Base rate (B1)** | P = mean(y) on train fold |
| **L2-only (B2)** | Logistic: L2 one-hot + confidence + ordinal + changed in prior 3m |
| **L1-only (M1)** | Logistic: L1 one-hot + confidence + staleness/1000 + `late_cycle` flag |

---

## Primary results (H1 = 3 months)

### Gate summary

| Gate | Required | Result |
|------|----------|--------|
| **E1-S1** M1 beats persistence | ≥3/5 folds | **4/5 PASS** |
| **E1-S2** M1 beats L2-only | ≥3/5 folds | **0/5 FAIL** |
| **E1-S3** Mean OOS Brier M1 < L2 | Yes | **FAIL** (0.150 vs 0.106) |
| **E1-S4** No lookahead | — | **PASS** |

### Fold-by-fold Brier (H1)

| Test year | Event rate | Brier persist | Brier L2-only | Brier L1-only | L1 beats persist? | L1 beats L2? |
|-----------|------------|---------------|---------------|---------------|-------------------|--------------|
| 1996 | 16.7% | 0.1667 | **0.1197** | 0.1399 | Yes | No |
| 2001 | 0.0% | **0.0000** | **0.0066** | 0.0408 | No | No |
| 2006 | 25.0% | 0.2500 | **0.1187** | 0.1907 | Yes | No |
| 2011 | 33.3% | 0.3333 | **0.1968** | 0.2388 | Yes | No |
| 2016 | 16.7% | 0.1667 | **0.0881** | 0.1411 | Yes | No |

**Mean OOS Brier (H1):**

| Model | Mean Brier |
|-------|------------|
| Persistence | 0.1833 |
| **L2-only** | **0.1060** |
| L1-only | 0.1502 |
| Base rate | 0.1501 |

L2-only achieves the lowest mean Brier on every fold and in aggregate. L1-only is similar to base rate and worse than L2-only throughout.

---

## Exploratory results (H2 = 6 months)

**Does not change verdict.**

| Model | Mean OOS Brier (H2) |
|-------|---------------------|
| Persistence | 0.1500 |
| **L2-only** | **0.0913** |
| L1-only | 0.1340 |

L1 beats persistence in 3/5 folds at H2 but **never** beats L2-only (0/5). Longer horizon does not rescue the credit→macro lead-lag hypothesis.

---

## Diagnostics (non-gating)

### L1 phase → H1 deterioration rate (in-sample descriptive)

| L1 phase | n | P(deterioration within 3m) |
|----------|---|----------------------------|
| expansion | 354 | 20.6% |
| late_cycle | 121 | 18.2% |
| contraction | 2 | 0.0% (n too small) |

`late_cycle` does not show higher forward deterioration than `expansion` in aggregate — no simple credit-cycle narrative in raw rates.

---

## Interpretation

### What worked

- **L2-only** reliably predicts future L2 deterioration better than persistence and base rate — current macro state is informative about near-term macro transitions.
- Month-end sampling (480 rows vs 10k+ daily) is appropriate for L2 monthly physics.

### What failed

- **L1 does not lead L2 OOS** for deterioration at 3-month horizon. Architecture hypothesis (L1→L2 lead-lag) is **not supported** by this test.
- Beating persistence alone (4/5) reflects that predicting P=0 is weak when event rate ≈ 20% — not evidence of credit skill.

### Consistency with P3-E0

| Experiment | Finding |
|------------|---------|
| P3-E0 | Full snapshot did not beat L6-only for L6 transitions |
| P3-E1 | L1-only does not beat L2-only for L2 deterioration |

Domain-specific baselines (current state of target layer) dominate cross-layer predictors in both experiments.

### Honest failure mode

Do **not** tune L1/L2 rules to pass. Document that UMSM L1 credit phase, as currently encoded, does not add OOS information about L2 deterioration beyond current L2 phase.

---

## Process compliance

| Rule | Status |
|------|--------|
| UMSM snapshots only | ✓ |
| No layer rule changes | ✓ |
| No threshold tuning | ✓ |
| No trading / P&L | ✓ |
| No L6 target | ✓ |
| No `mve/` changes | ✓ |
| Walk-forward OOS | ✓ |

---

## Implications

| Item | Recommendation |
|------|----------------|
| L1 as macro leading indicator | **Not supported** by P3-E1 |
| Forecast composer L1 weight | Do not overweight L1 for L2 transition forecasts |
| P3-E2 (stress/drawdown) | May proceed as separate hypothesis — not blocked, not implied |
| Layer changes | **None** — measure-only null result |

---

## Reproduce

```powershell
python scripts/skill/run_p3_e1.py
```

---

## References

- `docs/P3_E1_CREDIT_TO_MACRO_PLAN.md`
- `docs/P3_E0_REPORT.md`
- `docs/validation_artifacts/p3/p3_e1_credit_to_macro.json`
