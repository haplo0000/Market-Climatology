# Atlas A4 Report — Human-Readable Market-State Narrative

**Status:** Implemented — rule-based composition only  
**Authority:** `docs/ATLAS_A4_NARRATIVE_PLAN.md`, `docs/UMSM_MISSION_LOCK.md`  
**Date:** 2026-06-24

---

## Executive summary

Atlas A4 converts A0–A3 outputs into a **concise, sectioned narrative** for human readers. Templates are fixed; every sentence traces to an existing Atlas field.

| Deliverable | Status |
|-------------|--------|
| `umsm/atlas/narrative.py` | Done |
| CLI `atlas narrative` / `narrative-date` | Done |
| Sections A–D + required footer | Done |
| Unit tests | 6 passing (31 total atlas tests) |
| LLM / learning / layer changes | None |

---

## CLI

```bash
python -m umsm atlas narrative
python -m umsm atlas narrative-date 2026-06-24
```

---

## Narrative sections

### A. State Summary

- Regime (natural-language label)
- L1–L4, L6 phases with phrase lexicon
- L5 phase + coherence bucket
- Dissent summary + prose paragraph
- Staleness caveat when `macro_stale`

### B. Historical Context

- Frequency, rarity class, first occurrence, peak period, timeline classification
- Prose: count, absent-years clause, decade pattern, rarity drift

### C. Analog Context

- Top 3 analogs with similarity + one-sentence explanation each
- Cluster characterization (tight year, span, dissent match)

### D. Episode Context

- Strongest episode overlap
- Cluster/scatter assessment + prose

### Footer (required)

`Historical context only. Not a forecast. Not trading advice.`

---

## Traceability

| Sentence source | Atlas module |
|-----------------|--------------|
| Phases, regime, dissent | A0 fingerprint |
| Frequency, rarity class | A2 `StateRarityReport` |
| First, peak, decade pattern, episodes, drought | A3 `StateTimelineReport` |
| Top-3 analog lines | A0 `find_nearest` + A1 `explain_analog` |

---

## Spot check (2026-06-24, E8)

- States fear vs uptrend with L1-L3, L3-L6 dissent
- **Emerging** timeline; first occurrence 2025-02-24
- Three 2025 analog twins at similarity 0.95
- Episode-scattered (E8 overlap 1%)
- Macro staleness caveat present

---

## Spot check (2008-09-15, Lehman)

- Episode-clustered: E1 overlap 60%
- Peak year 2008
- Long drought between 2000s and 2020s clusters

---

## Mission compliance

| Requirement | Met |
|-------------|-----|
| Rule-based only | Yes |
| No LLM | Yes |
| No forecasts / trading / alpha | Yes |
| No new layers / learning / mve | Yes |
| Required footer | Yes |

---

## References

- `docs/ATLAS_A4_NARRATIVE_PLAN.md`
- `docs/ATLAS_A3_REPORT.md`
- `docs/ATLAS_A2_REPORT.md`
