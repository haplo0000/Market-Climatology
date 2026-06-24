# MVE → UMSM migration plan (Phase 2A)

**Status:** Step A complete — skeleton only  
**Rule:** `mve/` remains frozen validation evidence. No files in `mve/` are modified.

---

## Purpose

UMSM is the production research platform. MVE is the historical experiment that validated L1→L2 coupling (MVE 1.3 `proceed_phase_2`). Migration **copies proven logic**; it does not rewrite or delete MVE.

---

## What migrates vs what stays

| MVE artifact | UMSM destination | Action |
|--------------|------------------|--------|
| `mve/config.yaml` L1/L2/L6 rules | `config/layers.yaml` | **Copied verbatim** (done Step A) |
| `mve/config.yaml` FRED/Yahoo series | `config/series_catalog.yaml` | **Copied** (L1/L2/L6 only) |
| `mve/states.py` L1/L2/L6 functions | `umsm/layers/l1.py`, `l2.py`, `l6.py` | **Port verbatim** (Step D) |
| `mve/ingest_fred.py` | `umsm/ingest/fred.py` | **Port** + CSV fallback (Step C) |
| `mve/ingest_fred_csv.py` | `umsm/ingest/fred_csv.py` | **Port** (Step C) |
| `mve/ingest_yahoo.py` | `umsm/ingest/yahoo.py` | **Port** (Step C) |
| `mve/db.py` observations/prices | `umsm/db/migrations/` | **Re-schema** for UMSM tables (Step B) |
| `mve/snapshots.py` | `umsm/snapshot/composer.py` | **Extend** to full SystemSnapshot (Step E) |
| `mve/transitions*.py`, `inference.py`, `report*.py` | — | **Do not migrate** (MVE validation only) |
| `mve/data/mve.sqlite` | — | **Never overwrite**; optional parity reference |
| `mve/MVE_*.md` | — | **Frozen reports** |

---

## Layer mapping

| Layer | MVE | UMSM Phase 2A |
|-------|-----|---------------|
| L1 | Active (MVE 1.3 rules) | Port verbatim |
| L2 | Active | Port verbatim |
| L3 | Not in MVE | **Placeholder** (no ingest, no estimator) |
| L4 | Not in MVE | **Placeholder** (no ingest, no estimator) |
| L5 | Not in MVE | **Stub** per LAYER_DEFINITIONS v1.1 |
| L6 | Active | Port verbatim |

---

## Database separation

| Database | Purpose |
|----------|---------|
| `mve/data/mve.sqlite` | Frozen MVE 1.0–1.3 validation run |
| `data/umsm.sqlite` | Phase 2A platform (new) |

No shared database file. Parity tests (Step D) may **read** MVE DB for comparison; UMSM never writes to it.

---

## Step schedule (approved scope)

| Step | Deliverable | MVE dependency |
|------|-------------|----------------|
| **A** ✅ | Skeleton + config | Copy rules only |
| **B** | SQLite schema + migrations | New tables per DATABASE_SCHEMA subset |
| **C** | Ingestion | Port ingest modules |
| **D** | L1/L2/L6 estimators + L3/L4/L5 placeholders | Port `states.py` verbatim |
| **E** | SystemSnapshot composer | Extend beyond MVE `snapshots` table |
| **F** | CLI: ingest, snapshot, report, status | New |

---

## Parity verification (Step D)

Compare UMSM vs MVE for **10 fixed dates** on L1/L2/L6 phase output. Thresholds must match exactly because rules are verbatim copies.

---

## Explicit non-migration

- Episode / quarterly inference (MVE 1.3 gates)
- Forecast, learning, interaction weight updates
- PostgreSQL / TimescaleDB
- Any trading, scanner, or execution code
