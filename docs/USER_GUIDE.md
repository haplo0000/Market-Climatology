# UMSM User Guide — Market-State Intelligence

**Audience:** Researchers and risk reviewers using UMSM snapshots  
**Mission:** `docs/UMSM_MISSION_LOCK.md`  
**Not included:** forecasts, trading signals, alpha claims

---

## Quick start

```powershell
# Initialize (once)
python -m umsm db init
python -m umsm ingest
python -m umsm layers build
python -m umsm snapshot build

# Daily workflow
python -m umsm report latest      # full technical detail
python -m umsm report explain       # plain-language narrative
python -m umsm report staleness     # evidence-age dashboard
python -m umsm report health        # platform integrity
```

---

## Commands

### Snapshots

| Command | Purpose |
|---------|---------|
| `umsm snapshot build` | Compose snapshots from layer states |
| `umsm snapshot latest` | Short summary |
| `umsm snapshot date YYYY-MM-DD` | Summary for one date |

### Reports

| Command | Purpose |
|---------|---------|
| `umsm report latest` | Layers, staleness, L5 dissent, graph seed |
| `umsm report date YYYY-MM-DD` | Same for historical date |
| `umsm report explain` | **Narrative** for latest — best for humans |
| `umsm report explain-date YYYY-MM-DD` | Narrative for a date |
| `umsm report staleness` | Staleness bands per layer |
| `umsm report range START END` | Regime and phase counts over window |
| `umsm report health` | Missing snapshots, isolation, ingest lag |
| `umsm report episodes` | List stress episodes E1–E8 |
| `umsm report episode E1` | Episode narrative + snapshot explain |
| `umsm report episode 2008-09-15` | Episode by anchor date |

### Maintenance

| Command | Purpose |
|---------|---------|
| `umsm ingest` | Refresh observations |
| `umsm layers build` | Recompute layer states |
| `umsm status` | Platform summary |

---

## Reading a snapshot

1. **Regime** — L1+L2 classifier (`liquidity_expansion`, `growth_contraction`, etc.)
2. **Layer phases** — six subsystem views (see `docs/LAYER_DEFINITIONS.md`)
3. **Staleness** — check before trusting L2/L3/L4 (see `docs/STALENESS_POLICY.md`)
4. **L5** — `fragmented` / `redundant` / etc.; read `dissent_map` for opposing pairs
5. **No forecast** — description of *now*, not prediction of *next*

---

## Episode library

Pre-registered crisis windows from Phase 2E validation:

| ID | Date | Event |
|----|------|-------|
| E1 | 2008-09-15 | GFC / Lehman |
| E2 | 2011-08-08 | US downgrade |
| E3 | 2015-08-24 | China/oil scare |
| E4 | 2018-12-24 | Fed scare |
| E5 | 2020-03-16 | COVID |
| E6 | 2022-06-16 | Inflation shock |
| E7 | 2023-03-10 | SVB |
| E8 | 2026-06-24 | Latest sanity |

Docs: `docs/episodes/README.md`

---

## What UMSM will not tell you

- Whether to buy or sell
- SPX direction as a validated product
- That L1 “leads” L2 (P3-E1: **no skill detected**)
- That the full snapshot predicts L6 flips (P3-E0: **no skill detected**)

---

## Stabilization audit

```powershell
python scripts/stabilization/run_audit.py
```

Writes `docs/validation_artifacts/stabilization/snapshot_quality.json`.

---

## References

- `docs/STALENESS_POLICY.md`
- `docs/STABILIZATION_PLAN.md`
- `docs/PHASE_2E_E2_CRISIS_REPORT.md`
