# Phase 2E E2 Report — Layer Overlap (WP2)

**Date:** E2 execution  
**Data:** `data/umsm.sqlite` (10,208 dates)  
**Method:** Measure only — no threshold tuning, no layer/rule changes, no `mve/` modifications  
**Artifact:** `docs/validation_artifacts/e2/overlap.json`  
**Script:** `scripts/validation/e2_overlap.py`

---

## Executive summary

| Gate | Verdict |
|------|---------|
| **G2 Overlap** | **PASS** |

L3–L6 shows **structural opposition** (κ = 0.070, agreement 40.9%, L3–L6 dissent 90.1% in W365) — not price echo. L2–L4 κ is **low** (0.067), well below the 0.60 conditional threshold. INDPRO counterfactual (TCU-only L4 polarity offline) confirms overlap is **not solely INDPRO** (κ drops to 0.048).

No remediation applied per Rule V1.

---

## Structural overlap inventory

### κ and agreement (from E1 independence matrix)

| Pair | κ | Agreement % |
|------|---|-------------|
| L2–L4 | 0.0667 | 35.8% |
| L3–L6 | 0.0701 | 40.9% |

### Co-occurrence tables

| Combination | Count | Notes |
|-------------|-------|-------|
| L2 `expansion` AND L4 `strong` or `exceptional` | 2,855 / 4,276 | 66.8% of L2 expansion days |
| L2 `slowdown` AND L6 `uptrend` | 3,035 | Macro–price divergence common |
| L1 `expansion` AND L6 `uptrend` | 5,191 | Liquidity expansion + price uptrend |

### L3–L6 dissent (from L5 `dissent_pairs`)

| Window | L3–L6 dissent rate |
|--------|-------------------|
| Full history | 30.1% |
| Last 365d (252 trading days) | **90.1%** |

The W365 rate matches the full-review baseline (~90%). Full-history rate is lower because L5 was not active for the entire calendar; dissent measurement applies only where L5 rows exist.

---

## INDPRO counterfactual (analysis only)

**Hypothesis:** If INDPRO were removed from L4 (TCU-only), κ(L2,L4) would drop materially.

**Method:** Offline recomputation of L4 polarity using TCU level rules only (`capacity_util` observations), compared to L2 polarity encoding.

| Metric | Value |
|--------|-------|
| κ(L2, L4) — production L4 | 0.0667 |
| κ(L2, L4) — TCU-only counterfactual | 0.0477 |
| Counterfactual κ ≤ 0.50 | **Yes** |

**Conclusion:** Current L2–L4 polarity agreement is already low. Removing INDPRO from L4 would reduce κ further. Shared INDPRO does **not** explain high κ — κ was never high to begin with. L2–L4 **|ρ|** (0.419) reflects feature-vector correlation, not polarity collapse.

---

## G2 gate evaluation

| Criterion | Result | Verdict input |
|-----------|--------|---------------|
| L3–L6 high κ + high agreement (echo) | κ = 0.07, agreement 41% | Not triggered |
| L3–L6 high dissent + low κ (opposition) | 90.1% W365 dissent, κ = 0.07 | **Pass** pattern |
| L2–L4 κ > 0.85 | κ = 0.067 | Not triggered |
| L2–L4 κ > 0.60 AND TCU-only κ > 0.50 | Neither | Not triggered |

**G2: PASS**

---

## Observations (no remediation)

1. **L2 slowdown + L6 uptrend** (3,035 days) is expected under the design — macro slowdown does not require price downtrend on every day.
2. **L2 expansion → L4 strong** co-occurrence (67%) is economically coherent but κ remains low because polarity encoding treats `slowdown`/`weak` as neutral (0), not negative.
3. Perpetual L3–L6 dissent in W365 is **structural** (psychology vs price feedback), not a redundancy failure.

---

## References

- `docs/PHASE_2E_VALIDATION_PLAN.md` — WP2, G2
- `docs/validation_artifacts/e1/independence.json` — κ / agreement source
- `docs/PHASE_2E_E1_REPORT.md` — E1 context
