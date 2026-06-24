# Phase 2 Implementation Plan

**Status:** Awaiting approval — no code until accepted  
**Date:** 2026-06-23  
**Entry gate:** MVE 1.3 verdict `proceed_phase_2` (`mve/MVE_1_3_REPORT.md`)  
**Source of truth:** Phase 1 v1.1 docs + MVE 1.0–1.3 reports (frozen validation evidence)

---

## 1. Objective

Build the **first working UMSM snapshot platform**: ingest observations, estimate layer states (L1–L4, L6 active; L5 stub), compose a daily **SystemSnapshot**, and expose it via CLI — **without** forecasting, learning, trading, or scanning.

This is **Phase 2 Foundation** scoped to the snapshot pipeline first. Full `RESEARCH_ROADMAP.md` Phase 2 deliverables (PostgreSQL, all connectors, redundancy report CLI) are included incrementally where they support snapshots.

---

## 2. Scope Boundaries

### In scope

| Item | Notes |
|------|-------|
| Project skeleton (`umsm/` package) | Separate from frozen `mve/` |
| SQLite database (Phase 2) | Postgres-compatible schema subset; migration path documented |
| Observation ingestion (FRED, Yahoo L6-only) | Point-in-time `release_date`; CSV fallback |
| L1, L2, L3, L4, L6 rule-based state estimators | L1/L2/L6 rules **ported from MVE 1.3** (thresholds unchanged) |
| L5 stub state | Fixed placeholder per LAYER_DEFINITIONS |
| Daily `system_snapshots` materialization | Primary artifact per ARCHITECTURE v1.1 |
| Static seed interaction graph | Hypothesis edges only; no learning |
| Coarse regime tag on snapshot | Rule-based 5 regimes (simple V1) |
| CLI: `umsm ingest`, `umsm snapshot`, `umsm snapshot report`, `umsm status` | Default command = `snapshot` |
| Documentation update | README, PHASE_2_STATUS, schema notes |

### Explicitly out of scope

| Item | Deferred to |
|------|-------------|
| Trading bot, scanner, trade generation | Never / Phase 7 gated |
| Forecast composer, outcome tracker | Phase 4 |
| Recursive learning, weight updates | Phase 5 |
| PostgreSQL + TimescaleDB production deploy | Phase 2b or when single-user SQLite limits hit |
| L5 activation (external data, cross-layer stats) | Phase 3+ after upstream validation |
| MVE quarterly inference / episode gates | Frozen in `mve/` only |
| Autonomous threshold or model changes | Forbidden |
| AAII/COT connectors (L3) if blocked | Phase 2b — use FRED-only L3 minimum first |

---

## 3. Architecture Decision: SQLite First

`DATABASE_SCHEMA.md` targets PostgreSQL + TimescaleDB. For Phase 2 incremental delivery:

| Choice | Rationale |
|--------|-----------|
| **SQLite for Phase 2a** | User directive; MVE already proven on SQLite; single-machine research workflow |
| **Schema mirrors Postgres design** | Same table names, JSON columns as TEXT, UUIDs as TEXT — eases later migration |
| **Separate DB file** | `data/umsm.sqlite` — do **not** overwrite `mve/data/mve.sqlite` |

Postgres migration is a **documented Phase 2b** deliverable, not a blocker for snapshot pipeline.

---

## 4. Relationship to MVE

| Rule | Implementation |
|------|----------------|
| Preserve MVE as validation evidence | `mve/` directory **read-only**; no refactors; reports immutable |
| Port proven logic, don't rewrite blindly | L1/L2/L6 estimators copied from `mve/states.py` with schema adapter |
| Thresholds frozen | MVE 1.1 `config.yaml` L1/L2/L6 rules become `config/layers.yaml` defaults |
| Credit stress series | BAA10Y (`credit_stress`) — MVE 1.3 validated choice |
| No episode/quarterly scoring in UMSM | Transition testing stays in MVE artifacts only |

MVE answers: *"Does L1→L2 coupling exist on holdout?"*  
Phase 2 answers: *"Can we produce a daily, inspectable SystemSnapshot for all layers?"*

---

## 5. Incremental Implementation Steps

Each step is a small, reviewable increment. **Stop for approval after Step 0 (this document).**

### Step A — Skeleton & configuration (Week 1, day 1–2)

- Create `umsm/` package layout (see §6)
- `pyproject.toml` or `requirements.txt` at repo root
- `config/umsm.yaml`: meta, paths, backfill `1986-01-01`, layer configs
- `config/layers.yaml`: frozen L1/L2/L6 rules from MVE; L3/L4 minimum rules; L5 stub definition
- `config/series_catalog.yaml`: FRED/Yahoo series → layer mapping (`series_layer_map`)
- Entry point: `python -m umsm` or `umsm` console script

**Exit:** `umsm status` returns "not initialized" cleanly.

### Step B — Database schema (Week 1, day 2–3)

SQLite migrations in `umsm/db/migrations/`:

| Migration | Tables |
|-----------|--------|
| 001 | `layers`, `data_sources`, `series_catalog`, `series_layer_map` (seed) |
| 002 | `observations`, `ingestion_log` |
| 003 | `layer_states` |
| 004 | `regime_classifications` (minimal) |
| 005 | `system_snapshots` (**primary**) |
| 006 | `interaction_edges`, `hypothesis_versions` (seed static graph) |

No forecast/outcome/learning tables yet.

**Exit:** `umsm status` shows schema version + empty table counts.

### Step C — Observation engine (Week 1–2)

- `umsm/ingest/fred.py` — port from `mve/ingest_fred.py` + CSV fallback from `mve/ingest_fred_csv.py`
- `umsm/ingest/yahoo.py` — port from `mve/ingest_yahoo.py`; **L6-only** enforcement in catalog
- `umsm/ingest/engine.py` — orchestrate ingest, write `ingestion_log`, upsert observations
- Point-in-time: `release_date` lag per series (unchanged from MVE)
- Price calendar padding for pre-SPX dates (1986 backfill)

**Exit:** `umsm ingest` populates observations; provenance queryable.

### Step D — Layer state estimators (Week 2)

| Layer | Source | Approach |
|-------|--------|----------|
| **L1** | MVE 1.3 | NFCI + BAA10Y + T10Y2Y; partial-input confidence |
| **L2** | MVE 1.3 | UNRATE, INDPRO, CPI rules |
| **L3** | New (minimum) | FRED-only proxy: e.g. UMCSENT (consumer sentiment) + optional VIX as **context** only per DATA_SOURCES R4 |
| **L4** | New (minimum) | FRED: CP (corporate profits), corporate debt aggregate — no price-derived yields |
| **L5** | Stub | Fixed JSON: `{status: "stub", cross_layer_coherence: null, ...}` |
| **L6** | MVE 1.3 | SPX SMA trend rules; **only** layer reading `prices` table |

`umsm/layers/base.py` — shared interface: `estimate(as_of) -> LayerStateResult`  
`umsm/layers/l1.py` … `l6.py`, `l5_stub.py`

**Exit:** `umsm snapshot --date YYYY-MM-DD` computes all layer states for one day.

### Step E — SystemSnapshot composer (Week 2–3)

- `umsm/snapshot/composer.py`:
  - Run all layer estimators for `snapshot_date`
  - Attach staleness map, dissent map (initial: empty or simple cross-layer disagreement heuristic)
  - Classify coarse regime (5 regimes, rule-based from L1+L2)
  - Load static interaction graph from seed edges
  - Write one row to `system_snapshots` (immutable per date)
- Materialize `layer_states` rows linked to snapshot

**Exit:** Daily snapshot row with all 6 layers (L5 stub flagged).

### Step F — CLI commands (Week 3)

| Command | Purpose |
|---------|---------|
| `umsm ingest [--skip-fred] [--skip-yahoo]` | Run observation engine |
| `umsm snapshot [--date DATE] [--rebuild]` | Compose snapshot for date (default: latest trading day) |
| `umsm snapshot report [--date DATE]` | Human-readable snapshot report (layers, regime, staleness, graph summary) |
| `umsm status` | DB path, schema version, last ingest, last snapshot, layer freshness, observation counts |
| `umsm snapshot backfill --from 1986-01-01` | Batch snapshot generation (optional, slow) |

**Default:** `umsm` with no subcommand → `umsm snapshot report` (per README v1.1).

**Exit:** Researcher can run ingest → snapshot → report without touching MVE.

### Step G — Documentation (Week 3)

- Update `README.md` — Phase 2 status, CLI usage, MVE preservation note
- Add `docs/PHASE_2_STATUS.md` — step checklist, known gaps
- Add `docs/PHASE_2_SCHEMA.md` — SQLite subset vs full DATABASE_SCHEMA.md mapping
- Add `docs/MVE_TO_UMSM_PORT.md` — what was ported vs new

**Exit:** New contributor can onboard from docs alone.

---

## 6. Files to Create / Modify

### Create (new `umsm/` platform)

```
Market-Model/
├── pyproject.toml                          # or requirements.txt at root
├── config/
│   ├── umsm.yaml                           # global config
│   ├── layers.yaml                         # frozen thresholds (from MVE 1.1)
│   └── series_catalog.yaml                 # series → layer map
├── data/
│   └── .gitkeep                            # umsm.sqlite gitignored
├── umsm/
│   ├── __init__.py
│   ├── __main__.py                         # python -m umsm
│   ├── cli/
│   │   ├── __init__.py
│   │   ├── main.py                         # argparse entry
│   │   ├── ingest.py
│   │   ├── snapshot.py
│   │   └── status.py
│   ├── config.py                           # load YAML
│   ├── db/
│   │   ├── __init__.py
│   │   ├── connection.py
│   │   └── migrations/
│   │       ├── 001_reference.sql
│   │       ├── 002_observations.sql
│   │       ├── 003_layer_states.sql
│   │       ├── 004_regime.sql
│   │       ├── 005_system_snapshots.sql
│   │       └── 006_interaction_graph.sql
│   ├── ingest/
│   │   ├── __init__.py
│   │   ├── engine.py
│   │   ├── fred.py
│   │   ├── fred_csv.py
│   │   └── yahoo.py
│   ├── layers/
│   │   ├── __init__.py
│   │   ├── base.py
│   │   ├── l1.py                           # port MVE
│   │   ├── l2.py                           # port MVE
│   │   ├── l3.py                           # new minimum
│   │   ├── l4.py                           # new minimum
│   │   ├── l5_stub.py
│   │   └── l6.py                           # port MVE
│   ├── snapshot/
│   │   ├── __init__.py
│   │   ├── composer.py
│   │   ├── regime.py
│   │   └── report.py
│   └── models/
│       ├── __init__.py
│       ├── layer_state.py                  # dataclasses / typed dicts
│       └── system_snapshot.py
├── tests/
│   ├── test_l1_estimator.py                # parity vs MVE on sample dates
│   ├── test_snapshot_composer.py
│   └── test_layer_purity.py                  # no price in L1-L5 ingest
└── docs/
    ├── PHASE_2_IMPLEMENTATION_PLAN.md      # this document
    ├── PHASE_2_STATUS.md                   # created during implementation
    ├── PHASE_2_SCHEMA.md
    └── MVE_TO_UMSM_PORT.md
```

### Modify (existing)

| File | Change |
|------|--------|
| `README.md` | Phase 2 section, CLI quickstart, pointer to MVE reports |
| `.gitignore` (root or new) | `data/umsm.sqlite`, `.env` |

### Do NOT modify

| Path | Reason |
|------|--------|
| `mve/**` | Historical validation evidence (MVE 1.0–1.3) |
| `mve/MVE_*.md` | Frozen reports |
| `mve/config.yaml` thresholds | Reference only; copy to `config/layers.yaml` |

---

## 7. SystemSnapshot V1 Shape (Phase 2)

Aligned with `DATABASE_SCHEMA.md` `system_snapshots` JSONB fields (stored as TEXT JSON in SQLite):

```json
{
  "snapshot_date": "2026-06-23",
  "layer_states": [
    {"layer_id": 1, "layer_code": "L1", "state_data": {...}, "confidence": 0.8, "staleness_hours": 24},
    {"layer_id": 2, "layer_code": "L2", ...},
    {"layer_id": 3, "layer_code": "L3", ...},
    {"layer_id": 4, "layer_code": "L4", ...},
    {"layer_id": 5, "layer_code": "L5", "l5_status": "stub", ...},
    {"layer_id": 6, "layer_code": "L6", ...}
  ],
  "interaction_graph": {"edges": [...], "hypothesis_id": "H-linear-v1"},
  "staleness_map": {"L1": {"hours": 24, "flag": "ok"}, ...},
  "dissent_map": [],
  "regime_code": "liquidity_expansion",
  "regime_confidence": 0.6
}
```

No forecasts. No scores. No learning artifacts.

---

## 8. L3 / L4 Minimum V1 (Pre-Registered Before Code)

To avoid scope creep, Phase 2 uses **simple FRED-only** estimators:

### L3 (Psychology minimum)

| Input | Series | Rule sketch |
|-------|--------|-------------|
| Consumer sentiment | FRED `UMCSENT` | falling / stable / rising vs 3-month lookback |
| **Context only** | `VIXCLS` | flagged in `series_layer_map` as `context`, not primary |

State enum: `risk_on | neutral | risk_off` (3 values, documented thresholds).

### L4 (Companies minimum)

| Input | Series | Rule sketch |
|-------|--------|-------------|
| Corporate profits | FRED `CP` | YoY growth sign |
| Corporate debt | FRED `BCNSDODNS` or similar | rising / stable / falling |

State enum: `expansion | plateau | deterioration`.

These are **placeholders richer than L5 stub** but explicitly **minimum viable** — not full LAYER_DEFINITIONS vectors. Full state schemas arrive in Phase 3.

---

## 9. Risks

| ID | Risk | Likelihood | Impact | Mitigation |
|----|------|------------|--------|------------|
| R1 | **SQLite vs Postgres drift** | Medium | Migration pain later | Schema map doc; avoid SQLite-only SQL |
| R2 | **Duplicating MVE logic** | Medium | Bug divergence | Parity tests on L1/L2/L6 for 10 fixed dates vs `mve.sqlite` |
| R3 | **L3/L4 rules feel arbitrary** | High | Low trust in snapshot | Document as Phase 2 minimum; no scoring claims |
| R4 | **Layer purity violation** | Medium | Architecture breach | `test_layer_purity.py`; catalog `is_price_series` guard |
| R5 | **MVE 1.3 100% hit rate overfitting concern** | Medium | Overconfidence in L1/L2 | Phase 2 does not re-run MVE gates; snapshot ≠ validation |
| R6 | **FRED API unavailable** | Medium | Ingest fails | CSV fallback (proven in MVE 1.3 backfill) |
| R7 | **Scope creep into forecasting** | Medium | Scanner drift | No forecast tables in Phase 2 migrations |
| R8 | **1986 backfill runtime** | Low | Slow first run | `snapshot backfill` optional; daily incremental default |
| R9 | **AAII/COT licensing** | Medium | L3 incomplete | FRED sentiment first; defer AAII to 2b |
| R10 | **Perfect-separation / redundant layers** | Medium | Snapshot noise | Redundancy matrix in `snapshot report` (read-only, no gates) |

---

## 10. Phase 2 Exit Criteria (This Increment)

| # | Criterion |
|---|-----------|
| 1 | `umsm ingest` + `umsm snapshot` produces daily `system_snapshots` for latest date |
| 2 | All 6 layers present (L5 = stub, explicitly labeled) |
| 3 | L1/L2/L6 match MVE rules on parity test dates |
| 4 | No price data ingested outside L6 catalog entries |
| 5 | `umsm snapshot report` readable by human without SQL |
| 6 | `umsm status` shows health (DB, ingest age, snapshot age, staleness flags) |
| 7 | MVE directory untouched; reports preserved |
| 8 | No forecast, learning, or trade code exists |

**Not required for Phase 2a exit:** PostgreSQL, AAII/COT, full L3/L4 state vectors, redundancy gates, historical backfill of all snapshots back to 1986.

---

## 11. Estimated Timeline

| Step | Duration |
|------|----------|
| A — Skeleton | 1–2 days |
| B — Schema | 1 day |
| C — Ingest | 2–3 days |
| D — Layers | 3–4 days |
| E — Composer | 2 days |
| F — CLI | 1–2 days |
| G — Docs + tests | 2 days |
| **Total Phase 2a** | **~2–3 weeks part-time** |

---

## 12. Approval Request

Before writing code, please confirm or adjust:

1. **SQLite first** (`data/umsm.sqlite`) vs immediate PostgreSQL
2. **L3/L4 minimum** (FRED sentiment + corporate profits/debt) vs defer L3/L4 to stub-like placeholders
3. **Port MVE L1/L2/L6 verbatim** vs re-express in new schema only
4. **New `umsm/` package** vs extend `mve/` (recommended: separate package, frozen MVE)
5. **Phase 2a scope** — snapshot pipeline only; Postgres + full DATA_SOURCES connectors as Phase 2b

**Reply with approval (or edits) to begin Step A.**

---

*References: `README.md` v1.1, `docs/ARCHITECTURE.md`, `docs/DATABASE_SCHEMA.md`, `docs/RESEARCH_ROADMAP.md` Phase 2, `docs/LAYER_DEFINITIONS.md`, `docs/DATA_SOURCES.md`, `mve/MVE_1_3_REPORT.md`, `docs/MVE_1_3_PLAN.md`.*
