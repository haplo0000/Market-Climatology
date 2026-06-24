# Phase 2E E2 Report — L5 Validation (WP4)

**Date:** E2 execution  
**Data:** `data/umsm.sqlite` (10,208 L5 rows)  
**Method:** Measure only — distribution audit, meta-layer checks, offline sensitivity S1–S3  
**Artifact:** `docs/validation_artifacts/e2/l5.json`  
**Script:** `scripts/validation/e2_l5.py`

---

## Executive summary

| Gate | Verdict |
|------|---------|
| **G4 L5** | **CONDITIONAL** |

All five meta-layer checks **pass**. L5 is **not** an L6 proxy (r = 0.23). S1 (no L6) does **not** show L6 dominance (fragmented share **increases** when L6 excluded). **Conditional** triggered by plan criterion: `aligned` < 5% (3.55%) **and** mean coherence W365 < 0.35 (0.258) — low alignment is documented, not auto-fail when episodes are plausible (G3 PASS).

No remediation applied per Rule V1.

**Phase 3 composer input:** L5 is fit as a **meta-layer** (rule-compliant, dissent_map populated), with **low aligned share** documented as a structural property — not a blocker under conditional acceptance if G5 were satisfied.

---

## Distribution audit (full history)

| Statistic | Value | Full-review baseline |
|-----------|-------|---------------------|
| `fragmented` share | **34.84%** | 34.8% |
| `redundant` share | **32.77%** | 32.8% |
| `mixed` share | 27.67% | — |
| `aligned` share | **3.55%** | 3.5% |
| `transitioning` share | 1.18% | — |
| Mean coherence (full) | 0.537 | — |
| Mean coherence (365d) | **0.258** | 0.258 |
| Mean L5 confidence | 0.296 | Low when macro stale — expected |
| L3–L6 dissent rate (full) | 30.1% | — |
| L3–L6 dissent rate (365d) | **90.1%** | 90.1% |

Distribution confirms full-system review baselines.

---

## Meta-layer checklist

| Check | Description | Result |
|-------|-------------|--------|
| **L5-1** | `rule_l5a == layer_states_only` on 100% of rows | **PASS** (10,208/10,208) |
| **L5-2** | No `observations` reads in estimator | **PASS** (source audit) |
| **L5-3** | `dissent_map` length == `dissent_pairs` count (5 sample snapshots) | **PASS** (5/5) |
| **L5-4** | L5 phase vs L6 polarity correlation ≤ 0.9 | **PASS** (r = 0.226) |
| **L5-5** | Redundancy flags on L2–L4 when same polarity + high conf | **PASS** (3,655/3,655 days) |

**Meta all pass:** Yes

### dissent_map parity samples

| Date | dissent_map | dissent_pairs | Match |
|------|-------------|---------------|-------|
| 1986-01-02 | 0 | 0 | ✓ |
| 1996-02-05 | 0 | 0 | ✓ |
| 2006-03-21 | 0 | 0 | ✓ |
| 2016-05-02 | 4 | 4 | ✓ |
| 2026-06-24 | 2 | 2 | ✓ |

---

## Sensitivity analysis (offline)

| Scenario | fragmented % | redundant % | aligned % | mean coherence |
|----------|-------------|-------------|-----------|----------------|
| **Baseline** | 35.26% | 33.12% | 3.59% | 0.537 |
| **S1: no L6** | 41.93% | 22.96% | 9.11% | 0.530 |
| **S2: no L3** | 30.72% | 26.94% | 16.00% | 0.608 |
| **S3: neutral exclude** | 30.00% | 33.28% | 7.37% | 0.622 |

### S1 L6 dominance test

| Metric | Value |
|--------|-------|
| Fragmented % baseline | 35.26% |
| Fragmented % S1 (no L6) | 41.93% |
| Delta (baseline − S1) | **−6.67 pp** |
| Threshold for L6 dominance | > 20 pp drop |
| **S1 L6 dominance** | **No** |

Excluding L6 **increases** fragmentation — L5 is not L6-dominated.

---

## G4 gate evaluation

| Criterion | Result |
|-----------|--------|
| Meta checks all pass | Yes |
| L5 correlates with L6 > 0.9 | No (r = 0.23) |
| S1 L6 dominance | No |
| aligned < 5% AND coherence W365 < 0.35 | **Yes** → Conditional |

**G4: CONDITIONAL**

---

## L2–L4 redundancy note

κ(L2,L4) = 0.067 (low). Redundancy flags still fire on 3,655 days where L2 and L4 share polarity with confidence ≥ 0.35 — flags are **working**; κ is low because neutral phases dominate encoding.

---

## References

- `docs/PHASE_2E_VALIDATION_PLAN.md` — WP4, G4
- `docs/FULL_SYSTEM_REVIEW.md` — L5 baselines
- `umsm/layers/l5.py` — Rule L5-A implementation
