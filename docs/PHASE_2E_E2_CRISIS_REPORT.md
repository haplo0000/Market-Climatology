# Phase 2E E2 Report — Historical Crisis Review (WP3)

**Date:** E2 execution  
**Data:** `data/umsm.sqlite` — `system_snapshots` / `layer_states`  
**Method:** Measure only — pre-registered episodes E1–E8, qualitative rubric per plan  
**Artifact:** `docs/validation_artifacts/e2/crisis.json`  
**Script:** `scripts/validation/e2_crisis.py`

---

## Executive summary

| Gate | Verdict |
|------|---------|
| **G3 Episodes** | **PASS** |

**6/6** core episodes (E1–E6) rated **Plausible or Mixed** at system level. **0** episodes **Implausible**. E7 (SVB) and E8 (latest sanity) are supplementary.

No remediation applied per Rule V1.

---

## Episode summary table

| ID | Anchor | Primary date | Regime | System | L1 | L2 | L3 | L4 | L5 | L6 |
|----|--------|--------------|--------|--------|----|----|----|----|----|-----|
| E1 | 2008-09-15 / 10-10 | 2008-09-15 | liquidity_contraction | **Plausible** | Mixed | P | P | P | Mixed | P |
| E2 | 2011-08-08 | 2011-08-08 | liquidity_expansion | Mixed | Mixed | Mixed | Mixed | Mixed | Mixed | P |
| E3 | 2015-08-24 | 2015-08-24 | growth_contraction | Mixed | Mixed | Mixed | Mixed | Mixed | Mixed | P |
| E4 | 2018-12-24 | 2018-12-24 | growth_contraction | Mixed | Mixed | Mixed | Mixed | Mixed | Mixed | P |
| E5 | 2020-03-16 / 03-23 | 2020-03-16 | liquidity_contraction | Mixed | Mixed | Mixed | Mixed | Mixed | Mixed | P |
| E6 | 2022-06-16 | 2022-06-16 | growth_contraction | Mixed | Mixed | P | Mixed | Mixed | Mixed | Mixed |
| E7 | 2023-03-10 | 2023-03-10 | liquidity_contraction | Mixed | P | Mixed | Mixed | Mixed | Mixed | Mixed |
| E8 | 2026-06-24 | 2026-06-24 | growth_contraction | **Plausible** | Mixed | Mixed | P | Mixed | P | P |

*P = Plausible*

---

## Episode narratives

### E1 — GFC / Lehman (2008-09-15)

| Layer | Phase | Rating |
|-------|-------|--------|
| L1 | late_cycle | Mixed |
| L2 | slowdown | Plausible |
| L3 | fear | Plausible |
| L4 | deteriorating | Plausible |
| L5 | redundant | Mixed |
| L6 | downtrend | Plausible |

**Narrative:** Credit stress and macro weakness visible across L2–L4 and L6. L1 `late_cycle` rather than `contraction` — **Mixed** per plan caveat (L1 contraction sparse; HY/NFCI rules do not flip to contraction on this anchor). L5 `redundant` (coherence 0.74, no dissent pairs) reflects upstream polarity alignment during acute stress — not implausible.

**2008-10-10** (secondary anchor): L1 late_cycle, L2 slowdown, L3 caution, L4 deteriorating, L5 redundant, L6 downtrend — consistent with E1 story.

---

### E2 — 2011 US downgrade (2011-08-08)

Phases: L1 expansion, L2 expansion, L3 fear, L4 strong, L5 mixed, L6 range.

L6 `range` is plausible for post-downgrade chop. L3 fear vs L1/L2 expansion produces three L5 dissent pairs (L1–L3, L2–L3, L3–L4). System **Mixed** — monthly staleness on L2/L4 and expansion labels during risk-off week.

---

### E3 — 2015 China/oil scare (2015-08-24)

Phases: L1 expansion, L2 slowdown, L3 optimism, L4 weak, L5 fragmented, L6 range.

L3 `optimism` is **Mixed** (sentiment series may lag scare). L6 `range` acceptable. L5 fragmented with L1–L4 and L3–L4 dissent — system captures macro–activity split.

---

### E4 — 2018 Q4 Fed scare (2018-12-24)

Phases: L1 expansion, L2 slowdown, L3 optimism, L4 strong, L5 fragmented, L6 downtrend.

L6 downtrend is the clearest signal. L3 optimism vs L6 downtrend drives L3–L6 dissent. L4 `strong` vs weak activity narrative — **Mixed** (monthly INDPRO/TCU lag).

---

### E5 — COVID crash (2020-03-16)

Phases: L1 late_cycle, L2 expansion, L3 optimism, L4 weak, L5 fragmented, L6 range.

**Notable tension:** L2 `expansion` and L3 `optimism` on crash week — **Mixed** (monthly macro/sentiment staleness on daily calendar). L4 weak and L5 fragmented with dissent are plausible dislocation signals. L6 `range` on 3/16 (vs `downtrend` on 3/23 anchor) reflects intracrisis recovery chop — not implausible.

---

### E6 — 2022 inflation shock (2022-06-16)

Phases: L1 expansion, L2 slowdown, L3 fear, L4 strong, L5 fragmented, L6 downtrend.

L2 slowdown vs L6 downtrend is the intended test — both present. L4 `strong` vs L3 fear/L6 downtrend produces four dissent pairs. Coherence 0.0 — maximum fragmentation. System **Mixed**.

---

### E7 — SVB / bank stress (2023-03-10) — optional

Phases: L1 late_cycle, L2 slowdown, L3 caution, L4 weak, L5 mixed, L6 range.

L1 late_cycle is **Plausible** for bank-stress window. No L5 dissent — coherence 0.53. System **Mixed**.

---

### E8 — Latest sanity (2026-06-24)

Phases: L1 expansion, L2 slowdown, L3 fear, L4 stable, L5 fragmented, L6 uptrend.

**Documented split:** L3 fear vs L6 uptrend — L5 `fragmented` with L3–L6 dissent. System **Plausible** — matches full-system review finding.

---

## G3 gate evaluation

| Criterion | Result |
|-----------|--------|
| Core 6 (E1–E6) Plausible or Mixed | **6/6** |
| Implausible episodes | **0** |
| ≥2 Implausible | No |

**G3: PASS**

---

## Known risk areas (documented, not failed)

1. **L1 contraction sparse** — E1 Lehman rated Mixed on L1, not Implausible.
2. **Monthly staleness** — E3, E4, E5 show optimism/expansion on crisis anchors where monthly series lag daily stress.
3. **COVID L2 expansion** — warrants episode caveat in any Phase 3 narrative; not a gate failure under rubric.

---

## References

- `docs/PHASE_2E_VALIDATION_PLAN.md` — WP3, G3
- `docs/EPISODE_ANALYSIS.md` — L1 instrumentation caveats
