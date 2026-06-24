# UMSM Stabilization Plan

**Phase:** Stabilization (post–Mission Lock)  
**Authority:** `docs/UMSM_MISSION_LOCK.md`  
**Forecasting:** **PAUSED** — no composer, learning, trading, or skill experiments

---

## Goal

Make UMSM the **best market-state intelligence system possible**: honest daily snapshots, explainable history, visible staleness, and usable reporting — without predictive claims.

---

## Focus areas

| # | Area | Deliverables |
|---|------|----------------|
| 1 | **Snapshot quality** | Health checks, quality audit script, missing-snapshot detection |
| 2 | **Historical explainability** | `umsm report explain`, narrative reports per date |
| 3 | **Staleness handling** | `docs/STALENESS_POLICY.md`, `umsm report staleness`, policy bands in detail report |
| 4 | **Episode library** | `docs/episodes/`, `umsm report episode`, `umsm report episodes` |
| 5 | **Documentation** | User guide, stabilization status, mission lock cross-links |
| 6 | **User-facing reporting** | Extended CLI: explain, staleness, episode, health |

---

## Out of scope

- Forecast composer, `umsm forecast`, skill tests (P3 paused)
- Interaction weight learning, recursive learner
- Trading, signals, P&L
- Layer rule / threshold changes
- `mve/` modifications

---

## Work packages

| WP | Task | Status |
|----|------|--------|
| S1 | Stabilization plan + status docs | Active |
| S2 | Staleness policy document | Active |
| S3 | Reporting enhancements (explain, staleness, episode) | Active |
| S4 | Episode library (E1–E8) | Active |
| S5 | Snapshot quality audit script | Active |
| S6 | User guide | Active |
| S7 | G5 admin (MVE date gap) | Backlog |
| S8 | Stage 2 ingest planning doc | Backlog (months 7–9 per mission lock) |

---

## Success criteria

- `umsm report health` passes or documents known warnings honestly
- All eight episode primary dates have snapshots in DB
- User can explain any historical date in plain language without forecasts
- Staleness visible on every detail report with monthly caveats
- Episode library linked from CLI and docs

---

## References

- `docs/UMSM_MISSION_LOCK.md`
- `docs/PHASE_3_NULL_RESULTS_REVIEW.md`
- `docs/PHASE_2E_E2_CRISIS_REPORT.md`
