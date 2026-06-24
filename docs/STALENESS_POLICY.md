# Staleness Policy — UMSM

**Status:** Active (Stabilization Phase)  
**Authority:** `docs/UMSM_MISSION_LOCK.md` §P4  
**Layer logic:** **Unchanged** — this policy governs **reporting and interpretation** only

---

## Problem

UMSM builds **daily** snapshots. Several layers depend on **monthly** (or weekly) releases forward-filled between observations. Without explicit staleness policy, readers may treat a month-old macro phase as if it were updated today.

---

## Policy: forward-fill with visible staleness

| Principle | Rule |
|-----------|------|
| **Honesty** | Never hide `staleness_hours`; always show in reports |
| **No false refresh** | Do not fabricate daily macro phase changes without new observations |
| **Daily calendar retained** | Snapshots remain daily for alignment with L6 and crisis dating |
| **Interpretation** | Readers must check staleness band before acting on L2/L3/L4 phases |

This is **not** a change to estimators. Layers already compute `staleness_hours`; Stabilization makes bands and caveats visible.

---

## Reporting bands

| Band | Hours | Label | Typical layers |
|------|-------|-------|----------------|
| **fresh** | ≤ 168 (7d) | fresh | L6 daily; L1 daily/weekly series |
| **stale** | 168–720 (8–30d) | stale | L1 weekly edge cases |
| **very_stale** | > 720 (>30d) | very stale | L2, L3, L4 monthly (expected) |
| **missing** | none / sentinel | missing | data gap — investigate |

Composer legacy flags (`ok` / `stale` / `missing` at 168h) remain in DB; reports show **both** policy band and composer flag.

---

## Layer-specific guidance

| Layer | Primary cadence | Reader expectation |
|-------|-----------------|-------------------|
| **L1** | Daily / weekly | Usually fresh–stale |
| **L2** | Monthly | Often **very_stale** on daily calendar — normal |
| **L3** | Monthly (+ VIX daily context) | UMCSENT stale; VIX context may be fresh |
| **L4** | Monthly | Often **very_stale** — normal |
| **L5** | Same-day (layer states) | fresh — meta-layer from same-day inputs |
| **L6** | Daily | Usually fresh |

---

## When to use month-end subsample

For **macro-dominated analysis** (not daily price narrative), prefer **month-end** snapshots or month-end rows — see P3-E1 methodology. Daily snapshots remain canonical for the platform.

---

## CLI

```powershell
python -m umsm report staleness
python -m umsm report staleness-date 2022-06-16
```

Detail and explain reports include policy bands automatically.

---

## Future (not Stabilization)

| Option | Requires |
|--------|----------|
| Macro release-day snapshots | Mission amendment + implementation |
| Confidence decay by staleness | Versioned estimator change — gated |
| Subsampled “macro calendar” product | New read-only view, not layer change |

---

## References

- `umsm/snapshot/staleness.py` — band helpers
- `docs/PHASE_2E_E2_CRISIS_REPORT.md` — monthly staleness caveats
