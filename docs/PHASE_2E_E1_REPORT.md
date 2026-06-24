# Phase 2E E1 Report — Independence & MVE Parity

**Date:** E1 execution  
**Data:** `data/umsm.sqlite` (10,208 dates); `mve/data/mve.sqlite` (read-only)  
**Method:** Measure only — no threshold tuning, no layer/rule changes, no `mve/` modifications  
**Artifacts:** `docs/validation_artifacts/e1/independence.json`, `docs/validation_artifacts/e1/parity.json`  
**Scripts:** `scripts/validation/e1_independence.py`, `scripts/validation/e1_mve_parity.py`, `scripts/validation/run_e1.py`

---

## Executive summary

| Work package | Gate | Verdict |
|--------------|------|---------|
| **WP1** Layer independence (G1) | Mean \|ρ\|, unexplained \|ρ\| > 0.85 | **PASS** |
| **WP5** MVE parity (G5) | 10 dates × L1/L2/L6 exact phase match | **FAIL** |

**E1 overall:** **FAIL** — G5 fails because MVE `daily_states` has no row for **2026-06-24** (MVE max date **2026-06-23**). All **27** comparable phase checks (9 dates × 3 layers) **match exactly**.

No remediation applied per Rule V1.

---

## WP1 — Layer independence

**Population:** 10,208 calendar dates, layers L1–L6 (L5 excluded from κ/ρ pairs per plan).  
**Polarity encoding:** L5 `polarity_maps` in `config/layers.yaml`.  
**\|ρ\| method:** Mean of \|ρ\| across `polarity`, `confidence`, `staleness_hours` per pair.

### κ agreement matrix (Cohen's κ on polarity)

| Pair | κ |
|------|---|
| L1–L2 | 0.1762 |
| L1–L3 | 0.0043 |
| L1–L4 | −0.0271 |
| L1–L6 | 0.0728 |
| L2–L3 | 0.0665 |
| L2–L4 | 0.0667 |
| L2–L6 | 0.0463 |
| L3–L4 | 0.1836 |
| L3–L6 | 0.0701 |
| L4–L6 | 0.0523 |

**Highest κ:** L1–L2 (0.18), L3–L4 (0.18). **Lowest:** L1–L4 (−0.03).

### \|ρ\| matrix (mean across features)

| Pair | \|ρ\| |
|------|-------|
| L1–L2 | 0.1941 |
| L1–L3 | 0.2009 |
| L1–L4 | 0.1434 |
| L1–L6 | 0.1177 |
| L2–L3 | **0.5275** |
| L2–L4 | 0.4188 |
| L2–L6 | 0.1365 |
| L3–L4 | **0.6349** |
| L3–L6 | 0.3021 |
| L4–L6 | 0.3836 |

**Mean \|ρ\| across pairs:** **0.3060**

| Pair | \|ρ\| | Pre-explained overlap? |
|------|-------|-------------------------|
| L2–L4 | 0.4188 | Yes (INDPRO) — below 0.85 flag |
| L3–L6 | 0.3021 | Yes (psychology–price) — below 0.85 flag |

**Unexplained pairs with \|ρ\| > 0.85:** **none**

**Highest unexplained \|ρ\|:** L3–L4 (0.6349) — not flagged under G1 threshold.

### Exact polarity agreement rate

| Pair | Agreement % |
|------|-------------|
| L1–L2 | 53.7% |
| L1–L3 | 34.6% |
| L1–L4 | 44.9% |
| L1–L6 | 56.2% |
| L2–L3 | 31.6% |
| L2–L4 | 35.8% |
| L2–L6 | 41.2% |
| L3–L4 | 52.2% |
| L3–L6 | 40.9% |
| L4–L6 | 47.6% |

Low κ with moderate agreement % reflects neutral-phase prevalence and ordinal collapse to {-1,0,+1}.

### Redundancy flags (κ ≥ 0.60 pre-registered)

**None triggered.**

| Pair | κ | Flag threshold |
|------|---|----------------|
| L2–L4 | 0.0667 | 0.60 — **not flagged** |
| L3–L6 | 0.0701 | 0.60 — **not flagged** |

**Note:** Shared INDPRO (L2–L4) does **not** produce high κ on polarity maps despite \|ρ\| = 0.42 on feature series. Redundancy is visible in \|ρ\| but not in κ under current encoding.

### G1 gate evaluation

| Criterion | Threshold | Result |
|-----------|-----------|--------|
| Unexplained \|ρ\| > 0.85 | 0 pairs | Pass |
| Mean \|ρ\| | 0.306 ≤ 0.50 | Pass |
| Mean \|ρ\| | 0.306 ≤ 0.65 | Pass |

### WP1 verdict: **PASS**

---

## WP5 — MVE parity

**Dates (pre-registered):** 1987-10-19, 1998-10-08, 2008-10-10, 2009-03-09, 2011-08-08, 2015-08-24, 2018-12-24, 2020-03-23, 2022-06-16, 2026-06-24

**Layers:** L1, L2, L6 only

### Parity table

| Date | Layer | UMSM phase | MVE phase | Phase match | UMSM conf | MVE conf | Conf match |
|------|-------|------------|-----------|-------------|-----------|----------|------------|
| 1987-10-19 | L1 | late_cycle | late_cycle | ✓ | 0.80 | 0.80 | ✓ |
| 1987-10-19 | L2 | slowdown | slowdown | ✓ | 0.75 | 0.75 | ✓ |
| 1987-10-19 | L6 | range | range | ✓ | 0.85 | 0.85 | ✓ |
| 1998-10-08 | L1 | expansion | expansion | ✓ | 0.80 | 0.80 | ✓ |
| 1998-10-08 | L2 | slowdown | slowdown | ✓ | 0.75 | 0.75 | ✓ |
| 1998-10-08 | L6 | downtrend | downtrend | ✓ | 0.85 | 0.85 | ✓ |
| 2008-10-10 | L1 | late_cycle | late_cycle | ✓ | 0.80 | 0.80 | ✓ |
| 2008-10-10 | L2 | slowdown | slowdown | ✓ | 0.75 | 0.75 | ✓ |
| 2008-10-10 | L6 | downtrend | downtrend | ✓ | 0.85 | 0.85 | ✓ |
| 2009-03-09 | L1 | late_cycle | late_cycle | ✓ | 0.80 | 0.80 | ✓ |
| 2009-03-09 | L2 | contraction | contraction | ✓ | 0.75 | 0.75 | ✓ |
| 2009-03-09 | L6 | downtrend | downtrend | ✓ | 0.85 | 0.85 | ✓ |
| 2011-08-08 | L1 | expansion | expansion | ✓ | 0.80 | 0.80 | ✓ |
| 2011-08-08 | L2 | expansion | expansion | ✓ | 0.75 | 0.75 | ✓ |
| 2011-08-08 | L6 | range | range | ✓ | 0.85 | 0.85 | ✓ |
| 2015-08-24 | L1 | expansion | expansion | ✓ | 0.80 | 0.80 | ✓ |
| 2015-08-24 | L2 | slowdown | slowdown | ✓ | 0.75 | 0.75 | ✓ |
| 2015-08-24 | L6 | range | range | ✓ | 0.85 | 0.85 | ✓ |
| 2018-12-24 | L1 | expansion | expansion | ✓ | 0.80 | 0.80 | ✓ |
| 2018-12-24 | L2 | slowdown | slowdown | ✓ | 0.75 | 0.75 | ✓ |
| 2018-12-24 | L6 | downtrend | downtrend | ✓ | 0.85 | 0.85 | ✓ |
| 2020-03-23 | L1 | late_cycle | late_cycle | ✓ | 0.80 | 0.80 | ✓ |
| 2020-03-23 | L2 | slowdown | slowdown | ✓ | 0.75 | 0.75 | ✓ |
| 2020-03-23 | L6 | range | range | ✓ | 0.85 | 0.85 | ✓ |
| 2022-06-16 | L1 | expansion | expansion | ✓ | 0.80 | 0.80 | ✓ |
| 2022-06-16 | L2 | slowdown | slowdown | ✓ | 0.75 | 0.75 | ✓ |
| 2022-06-16 | L6 | downtrend | downtrend | ✓ | 0.85 | 0.85 | ✓ |
| 2026-06-24 | L1 | expansion | **missing** | — | 0.80 | — | — |
| 2026-06-24 | L2 | slowdown | **missing** | — | 0.75 | — | — |
| 2026-06-24 | L6 | uptrend | **missing** | — | 0.85 | — | — |

### Summary counts

| Metric | Value |
|--------|-------|
| Total checks | 30 |
| Phase mismatches | **0** |
| Confidence mismatches | **0** |
| Missing UMSM | **0** |
| Missing MVE | **3** (all 2026-06-24) |
| Comparable checks with both DBs | **27** |
| Exact phase match (comparable) | **27/27 (100%)** |

**MVE `daily_states` max date:** 2026-06-23  
**UMSM latest snapshot:** 2026-06-24

Failure cause is **coverage gap on frozen MVE artifact**, not port logic divergence on overlapping dates.

### G5 gate evaluation

| Criterion | Result |
|-----------|--------|
| 10/10 dates present in both DBs | **Fail** (1 date missing in MVE) |
| All phases exact match where comparable | **Pass** (27/27) |

### WP5 verdict: **FAIL**

---

## E1 overall verdict

| | |
|---|---|
| **Verdict** | **FAIL** |
| **Reason** | G5 requires 10/10 dates in MVE; 2026-06-24 absent from frozen `mve.sqlite` |
| **Partial credit** | L1/L2/L6 port matches MVE exactly on all 9 overlapping dates |
| **G1** | PASS — independence within acceptable \|ρ\| bounds |

Per `PHASE_2E_VALIDATION_PLAN.md` §6.2, **REJECT** of Phase 3 gate applies when G5 fails. E1 does not complete full 2E (episodes, L5 sensitivity remain).

---

## Observations (measurement only — not remediation)

1. **L2–L3** and **L3–L4** show highest \|ρ\| (0.53, 0.63) but remain below 0.85; worth tracking in WP2 overlap (E2).
2. **κ redundancy flags** did not fire for L2–L4 despite documented INDPRO overlap — polarity collapse hides agreement.
3. **MVE parity** on historical dates supports L1/L2/L6 verbatim port claim; latest-date gap is an artifact sync issue, not measured logic drift.

---

## Reproduce

```powershell
python scripts/validation/run_e1.py
```

---

## References

- `docs/PHASE_2E_VALIDATION_PLAN.md`
- `docs/FULL_SYSTEM_REVIEW.md`
- `docs/MVE_TO_UMSM_PORT.md`
