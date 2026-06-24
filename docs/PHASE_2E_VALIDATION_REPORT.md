# Phase 2E Validation Report — Evidence & Gate Verdict

**Status:** E1 + E2 complete (measure only)  
**Data:** `data/umsm.sqlite` (10,208 dates); `mve/data/mve.sqlite` (read-only parity)  
**Authority:** `docs/PHASE_2E_VALIDATION_PLAN.md`  
**Rule V1:** No threshold tuning, no layer/rule changes, no `mve/` modifications during validation.

---

## Overall verdict

# REJECT

**Reason:** **G5 MVE parity FAIL** — MVE `daily_states` has no row for **2026-06-24** (MVE max date **2026-06-23**). Per plan §6.2, G5 Fail → REJECT regardless of other gate results.

**Comparable parity:** 27/27 phase checks on dates present in both databases **match exactly** (9 dates × L1/L2/L6).

No remediation applied in 2E.

---

## Gate matrix

| Gate | Work package | Verdict | Evidence |
|------|--------------|---------|----------|
| **G1** Independence | WP1 (E1) | **PASS** | Mean \|ρ\| = 0.306; no unexplained \|ρ\| > 0.85 |
| **G2** Overlap | WP2 (E2) | **PASS** | L3–L6 opposition documented; INDPRO counterfactual done |
| **G3** Episodes | WP3 (E2) | **PASS** | 6/6 core episodes Plausible or Mixed; 0 Implausible |
| **G4** L5 | WP4 (E2) | **CONDITIONAL** | Meta checks pass; low aligned share + W365 coherence < 0.35 |
| **G5** MVE parity | WP5 (E1) | **FAIL** | 3 missing MVE rows for 2026-06-24 |
| **G6** Price rule | Catalog audit | **PASS** | `is_price_series: true` only on `spx_close` (L6) |
| **G7** Process | E1–E2 discipline | **PASS** | No rule/threshold/layer/mve changes |

**Conditional count:** 1 (G4) — within ACCEPT tolerance, but **G5 blocks**.

---

## Artifacts

| Step | JSON | Report |
|------|------|--------|
| E1 | `docs/validation_artifacts/e1/independence.json`, `parity.json` | `docs/PHASE_2E_E1_REPORT.md` |
| E2 | `docs/validation_artifacts/e2/overlap.json`, `crisis.json`, `l5.json` | `docs/PHASE_2E_E2_OVERLAP_REPORT.md`, `..._CRISIS_REPORT.md`, `..._L5_REPORT.md` |

**Scripts:** `scripts/validation/run_e1.py`, `scripts/validation/run_e2.py`

---

## WP1 — Layer independence (E1)

**Population:** 10,208 dates; L5 excluded from κ/ρ pairs.

### Highest |ρ| pairs

| Pair | \|ρ\| | κ | Pre-explained |
|------|-------|---|---------------|
| L3–L4 | 0.635 | 0.184 | No (below 0.85 fail) |
| L2–L3 | 0.528 | 0.066 | No |
| L2–L4 | 0.419 | 0.067 | Yes (INDPRO) |
| L3–L6 | 0.302 | 0.070 | Yes (psychology–price) |

**Mean \|ρ\|:** 0.306 → **PASS** (0.15–0.50 band).

**G1: PASS**

---

## WP2 — Layer overlap (E2)

See `docs/PHASE_2E_E2_OVERLAP_REPORT.md`.

| Finding | Value |
|---------|-------|
| κ(L2,L4) | 0.067 |
| κ(L3,L6) | 0.070 |
| L3–L6 dissent (W365) | 90.1% |
| TCU-only κ(L2,L4) | 0.048 |
| L2 slowdown + L6 uptrend days | 3,035 |

**G2: PASS** — L3–L6 shows opposition, not echo; L2–L4 κ below conditional thresholds.

---

## WP3 — Historical crisis reviews (E2)

See `docs/PHASE_2E_E2_CRISIS_REPORT.md`.

| Episode | System rating |
|---------|---------------|
| E1 GFC | Plausible |
| E2 2011 | Mixed |
| E3 2015 | Mixed |
| E4 2018 | Mixed |
| E5 COVID | Mixed |
| E6 2022 | Mixed |
| E7 SVB | Mixed |
| E8 Latest | Plausible |

**G3: PASS** (6/6 core)

---

## WP4 — L5 validation (E2)

See `docs/PHASE_2E_E2_L5_REPORT.md`.

| Phase | Share |
|-------|-------|
| fragmented | 34.8% |
| redundant | 32.8% |
| aligned | 3.5% |

- Meta checks L5-1 through L5-5: **all pass**
- L5 vs L6 correlation: **0.226**
- S1 L6 dominance: **no** (−6.7 pp fragmented when L6 removed)

**G4: CONDITIONAL** — low alignment documented; episodes plausible.

---

## WP5 — MVE parity (E1)

| Metric | Value |
|--------|-------|
| Pre-registered dates | 10 |
| Phase mismatches | 0 |
| Missing MVE | 3 (2026-06-24 × L1/L2/L6) |
| Comparable exact matches | 27/27 |

**G5: FAIL** — date gap on 2026-06-24; not a phase mismatch on comparable dates.

**Remediation path (not executed in 2E):** Refresh MVE snapshot to 2026-06-24 **or** remove 2026-06-24 from parity date list in a plan amendment — both require explicit gated action outside measure-only 2E.

---

## WP6 — G6 Price rule

Audit of `config/series_catalog.yaml`:

| Series | `is_price_series` | `primary_layer` |
|--------|-------------------|-----------------|
| spx_close | **true** | L6 |
| All other 10 series | false | L1–L4, L3 |

L5 source audit: no `observations` reads (L5-2 pass).

**G6: PASS**

---

## WP6 — G7 Process

No rule, threshold, layer logic, or `mve/` changes during E1 or E2.

**G7: PASS**

---

## Verdict logic (plan §6.2)

| Verdict | Conditions met? |
|---------|-----------------|
| ACCEPT | No — G5 Fail |
| CONDITIONAL ACCEPT | No — G5 Fail |
| **REJECT** | **Yes** — G5 Fail |

---

## Phase 3 gate

Phase 3 (**Forecast composer**) remains **closed** until G5 is resolved and validation re-run.

If G5 is remediated externally (MVE date refresh or plan date-list amendment with re-execution):

- Projected outcome with current evidence: **CONDITIONAL ACCEPT** (G4 Conditional only; all other gates Pass)
- Remediation documentation required for G4 low-alignment property

---

## References

- `docs/PHASE_2E_VALIDATION_PLAN.md`
- `docs/FULL_SYSTEM_REVIEW.md`
- `docs/PHASE_2E_STATUS.md`
