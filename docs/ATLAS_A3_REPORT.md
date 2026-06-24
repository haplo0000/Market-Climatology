# Atlas A3 Report — State Timeline

**Status:** Implemented — historical distribution only  
**Authority:** `docs/ATLAS_A3_TIMELINE_PLAN.md`, `docs/UMSM_MISSION_LOCK.md`  
**Date:** 2026-06-24

---

## Executive summary

Atlas A3 shows **how a composite market state moved through history** — first sighting, peak years, decade concentration, episode overlap, evolving rarity, and streak/drought structure.

| Deliverable | Status |
|-------------|--------|
| Timeline engine (`build_timeline_report`) | Done |
| CLI `atlas timeline` / `timeline-date` | Done |
| Explain integration (compact block) | Done |
| Rarity cross-link hint | Done |
| Unit tests | 5 passing (25 total atlas tests) |
| Layer / MVE changes | None |

---

## CLI

```bash
python -m umsm atlas timeline
python -m umsm atlas timeline-date 2026-06-24
```

### Output sections

1. Occurrence bounds (first, last, span, absent years)
2. Peak frequency (year, month)
3. Decade breakdown with pattern label
4. Episode overlap (E1–E8) with verdict
5. Rarity through time (four eras + drift label)
6. Bursts and droughts (streaks, gaps, clusters)
7. Yearly histogram (+ full date list when count ≤ 40)

---

## Spot checks (10,208-day corpus)

### E8 latest (2026-06-24)

| Metric | Value |
|--------|-------|
| First occurrence | 2025-02-24 |
| Decade pattern | **Emerging** (100% in 2020s) |
| Peak year | 2025 (72 days, 76%) |
| Episode verdict | Episode-scattered |
| Rarity drift | Emerging (absent pre-2025) |
| Longest streak | 65 days |
| Burst clusters | 3 (C1–C3) |

### Lehman (2008-09-15)

| Metric | Value |
|--------|-------|
| First occurrence | 2008-08-21 |
| Peak year | **2008** (21 days, 60%) |
| Episode verdict | **Episode-clustered** (E1 60%) |
| Decades | 2000s + 2020s (COVID echo cluster) |
| Longest absence | 2,904 trading days |

---

## Implementation

| Module | Role |
|--------|------|
| `umsm/atlas/timeline.py` | Timeline engine, formatters, CLI runner |
| `umsm/atlas/explain.py` | Compact timeline section in explain output |
| `umsm/atlas/rarity.py` | Cross-link to timeline |

---

## Mission compliance

Retrospective only. No forecasts, returns, alpha, layer changes, or `mve/` changes. Staleness caveat included for long macro-driven streaks.

---

## References

- `docs/ATLAS_A3_TIMELINE_PLAN.md`
- `docs/ATLAS_A2_REPORT.md`
