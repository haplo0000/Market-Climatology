# Phase 2B Step G — L3 Stage 1 Implementation Plan

**Status:** Approved direction — **plan only, no code yet**  
**Decision:** D) blended tiered; **Stage 1** = FRED `UMCSENT` (primary) + `VIXCLS` (context-only)  
**Deferred Stage 2:** AAII, CFTC COT  
**Explicitly excluded:** Fear & Greed, news sentiment, forecasts, trading, learning  
**Frozen:** `mve/`, L1/L2/L6 estimators, interaction graph learning  

**Authority chain:** `docs/PHASE_2B_L3_PSYCHOLOGY_PLAN.md` → this document → implementation  

---

## Stage 1 objective

Activate L3 Psychology in the SystemSnapshot pipeline using **one non-price primary survey series** (`UMCSENT`) and **one context-only vol index** (`VIXCLS`). L3 moves from `placeholder` → `active` in snapshots while AAII/COT remain documented but unimplemented.

**Success criteria (Step G exit):**

1. `consumer_sentiment` and `vix_context` ingested via existing FRED paths.
2. `estimate_l3` produces `psychology_phase` from **UMCSENT only** (VIX logged, never phase-driving).
3. `layers build` → `snapshot build` → `report latest` show L3 `[active]`.
4. Tests prove VIX context isolation and no price on L3.
5. `mve/` untouched.

---

## 1. Files to create / modify

### 1.1 Create

| File | Purpose |
|------|---------|
| `umsm/db/migrations/006_series_layer_role.sql` | Add `layer_role` column (`primary` \| `context`) to `series_catalog` |
| `tests/test_l3_stage1_estimator.py` | Fixed-date phase + VIX non-driving tests |
| `tests/test_l3_stage1_isolation.py` | Catalog purity: no price on L3; context role enforced |
| `tests/test_l3_stage1_ingest.py` | UMCSENT/VIX in observations after ingest |
| `docs/PHASE_2B_STATUS.md` | Stage tracker (Stage 1 in progress → complete) |

### 1.2 Modify

| File | Change |
|------|--------|
| `config/series_catalog.yaml` | Add `consumer_sentiment` (UMCSENT, L3 primary) + `vix_context` (VIXCLS, L3 context) |
| `config/layers.yaml` | Replace L3 placeholder with Stage 1 rules, enum, `status: active` |
| `umsm/db/seed.py` | Read `layer_role` from YAML; default `primary` |
| `umsm/ingest/fred.py` | Ingest new FRED series from catalog (no logic rewrite — catalog-driven) |
| `umsm/ingest/fred_csv.py` | Add `consumer_sentiment` + `vix_context` to `CSV_SERIES` map |
| `umsm/ingest/store.py` | Optional: `assert_context_series()` — block `layer_role=context` from being sole phase input (documentation guard) |
| `umsm/layers/l3.py` | Replace placeholder with UMCSENT rule estimator + VIX context read |
| `umsm/layers/common.py` | Reuse `latest_as_of`, `latest_n_months` (no new helpers required) |
| `umsm/snapshot/composer.py` | `LAYER_ACTIVE["L3"] = ("active", True)` |
| `umsm/layers/engine.py` | Update build summary strings (L3 active, not placeholder) |
| `umsm/snapshot/report.py` | Include L3 in active layer phase counts; health check for L3 staleness; stub summary = L4+L5 only |
| `umsm/cli/status.py` | Show L3 as active; latest L3 in status line |
| `docs/PHASE_2_STATUS.md` | Link to Phase 2B Stage 1 |
| `docs/PHASE_2B_L3_PSYCHOLOGY_PLAN.md` | Add § "Stage 1 implemented scope" pointer (one paragraph) |

### 1.3 Do not create (Stage 2)

| File | Reason |
|------|--------|
| `umsm/ingest/aaii.py` | Deferred |
| `umsm/ingest/cot.py` | Deferred |
| Forecast / learning / trading modules | Out of scope |

### 1.4 Do not modify

| Path | Rule |
|------|------|
| `mve/**` | Frozen validation baseline |
| `umsm/layers/l1.py`, `l2.py`, `l6.py` | Thresholds frozen |
| `umsm/snapshot/graph_seed.py` | No edge-weight learning |
| `config/layers.yaml` L1/L2/L6/L4/L5 sections | Unchanged |

---

## 2. DB changes

### 2.1 Migration `006_series_layer_role.sql`

```sql
ALTER TABLE series_catalog
ADD COLUMN layer_role TEXT NOT NULL DEFAULT 'primary'
    CHECK (layer_role IN ('primary', 'context'));

-- Enforce: context series cannot be price
-- (existing CHECK already: is_price_series => L6 only)
```

**Apply via:** `python -m umsm db init` (idempotent migration runner).

### 2.2 No other schema changes

| Table | Stage 1 usage |
|-------|---------------|
| `observations` | Store UMCSENT + VIXCLS rows |
| `layer_states` | L3 rows with `estimator_version: v1-rules-l3-stage1` |
| `system_snapshots` | L3 `active: true` in JSON |
| `layer_isolation_violations` | Unchanged — ingest guards |

### 2.3 Re-seed after migration

`db init` re-runs `seed_series_catalog` → upserts 10 series (8 existing + 2 L3).

---

## 3. Data series additions

### 3.1 `config/series_catalog.yaml`

```yaml
  consumer_sentiment:
    fred_id: "UMCSENT"
    primary_layer: "L3"
    layer_role: "primary"
    frequency: "monthly"
    release_lag_days: 20
    is_price_series: false
    series_name: "University of Michigan Consumer Sentiment"

  vix_context:
    fred_id: "VIXCLS"
    primary_layer: "L3"
    layer_role: "context"
    frequency: "daily"
    release_lag_days: 1
    is_price_series: false
    series_name: "CBOE Volatility Index (context only)"
```

### 3.2 `umsm/ingest/fred_csv.py` additions

| `series_id` | FRED id | CSV URL suffix | Default lag |
|-------------|---------|----------------|-------------|
| `consumer_sentiment` | `UMCSENT` | `id=UMCSENT` | 20 |
| `vix_context` | `VIXCLS` | `id=VIXCLS` | 1 |

### 3.3 Ingest behavior

- Both series ingested on `python -m umsm ingest` (existing FRED API → CSV fallback).
- `assert_series_ingest_allowed` runs for both; `is_price_series=false`, `primary_layer_id=3`.
- `prune_stale_observations` includes new series automatically via catalog.

### 3.4 Point-in-time

Same as L2 monthly series: `release_date <= as_of` filter in `latest_as_of` / `latest_n_months`.

### 3.5 Stage 2 placeholders (catalog comments only)

```yaml
  # aaii_sentiment:  # Stage 2 — not ingested
  # cot_spx_net_spec:  # Stage 2 — not ingested
```

No DB rows until Stage 2.

---

## 4. L3 scoring rule (Stage 1 — frozen before backfill)

### 4.1 `config/layers.yaml` (replace L3 block)

```yaml
l3:
  status: "active"
  field: "psychology_phase"
  values: ["fear", "caution", "neutral", "optimism", "euphoria"]
  lookback_months: 3
  primary_series: ["consumer_sentiment"]
  context_series: ["vix_context"]
  rules:
    fear:
      umcsent_max: 65.0
      umcsent_delta_3m_max: -10.0
      logic: "umcsent <= umcsent_max OR umcsent_delta_3m <= delta_max"
    euphoria:
      umcsent_min: 100.0
      umcsent_delta_3m_min: 5.0
      logic: "umcsent >= umcsent_min AND umcsent_delta_3m >= delta_min"
    optimism:
      umcsent_min: 88.0
      logic: "umcsent >= umcsent_min"
    caution:
      umcsent_max: 78.0
      umcsent_delta_3m_max: -3.0
      logic: "umcsent <= umcsent_max OR umcsent_delta_3m <= delta_max"
    default: "neutral"
  context:
    vix_phase_driving: false
```

**Evaluation order:** `fear` → `euphoria` → `caution` → `optimism` → `neutral` (extremes first, mirrors L1).

### 4.2 Inputs computed in `estimate_l3`

| Key | Source | Computation |
|-----|--------|-------------|
| `consumer_sentiment` | `consumer_sentiment` | Latest level ≤ as_of |
| `umcsent_delta_3m` | `consumer_sentiment` | `level[t] - level[t-3mo]` via `latest_n_months(..., 4)` |
| `vix_context` | `vix_context` | Latest level ≤ as_of — **context only** |

### 4.3 Phase logic (pseudocode — verbatim port pattern from `l1.py`)

```
if umcsent is None:
    phase = "neutral"
elif fear rules: phase = "fear"
elif euphoria rules: phase = "euphoria"
elif caution rules: phase = "caution"
elif optimism rules: phase = "optimism"
else: phase = "neutral"
```

**Hard rule:** No branch references `vix_context`. VIX appears only in `inputs` and `context` sub-object.

### 4.4 Confidence (Stage 1 — single primary)

```
if umcsent is None:
    confidence = 0.20
else:
    confidence = 0.50   # Stage 1 max: 1 of 3 future primaries present
    if umcsent_delta_3m is not None:
        confidence = 0.65
```

Stage 2 will restore full formula: `0.35 + 0.45 * (present / 3)`.

### 4.5 Staleness

| Source | Driver |
|--------|--------|
| Primary | `consumer_sentiment` observation age (max hours vs as_of) |
| Context | `vix_context` logged in `context.vix_context.staleness_hours` only |

Flags per `DATA_SOURCES.md` L3: `ok` ≤7d, `stale` 7–14d, `missing` >14d or no UMCSENT.

Monthly UMCSENT will often show `stale` between releases — **expected**; document in report, do not treat as failure.

### 4.6 `state_data` shape

```json
{
  "layer": "L3",
  "status": "active",
  "field": "psychology_phase",
  "phase": "caution",
  "confidence": 0.65,
  "staleness_hours": 720.0,
  "inputs": {
    "consumer_sentiment": 68.2,
    "umcsent_delta_3m": -4.1,
    "vix_context": 19.5
  },
  "context": {
    "vix_context": {
      "value": 19.5,
      "role": "context",
      "used_for_phase": false
    }
  },
  "stage": "2B-1"
}
```

`estimator_version`: `v1-rules-l3-stage1`

---

## 5. Snapshot / reporting changes

### 5.1 `umsm/snapshot/composer.py`

```python
LAYER_ACTIVE = {
    ...
    "L3": ("active", True),   # was ("placeholder", False)
    "L4": ("placeholder", False),
    ...
}
```

Snapshots recomposed after `layers build`; no composer logic change beyond active flag.

### 5.2 `umsm/snapshot/report.py`

| Report | Change |
|--------|--------|
| `format_detail_report` | L3 in "Active layer inputs"; show `context.vix_context.used_for_phase=false` |
| `format_range_report` | Add L3 to `phase_counts` alongside L1/L2/L6 |
| `run_health_checks` | L3 staleness warning if UMCSENT >45d behind snapshot (monthly); stub summary = L4+L5 only |
| `format_health_report` | "L3: active (Stage 1 — UMCSENT primary)" |

### 5.3 `umsm/cli/status.py`

- Latest line: include L3 phase when active.
- Stub lines: L4 placeholder, L5 stub only (remove L3 from stub list).

### 5.4 Regime classifier

**No change in Stage 1.** `umsm/snapshot/regime.py` remains L1+L2 only. L3-in-regime deferred to Stage 2/2C.

### 5.5 Rebuild pipeline (operator)

```powershell
python -m umsm db init          # apply 006 + re-seed
python -m umsm ingest           # fetch UMCSENT + VIXCLS
python -m umsm layers build     # active L3
python -m umsm snapshot build     # refresh all snapshots
python -m umsm report latest
python -m umsm report health
```

---

## 6. Tests

### 6.1 `tests/test_l3_stage1_estimator.py`

| Test | Assertion |
|------|-----------|
| `test_fear_phase_low_umcsent` | UMCSENT=60, delta=-12 → `fear` |
| `test_euphoria_phase` | UMCSENT=102, delta=+6 → `euphoria` |
| `test_neutral_default` | UMCSENT=82, delta=0 → `neutral` |
| `test_vix_does_not_drive_phase` | Same UMCSENT; VIX=12 vs VIX=80 → **same phase** |
| `test_missing_umcsent` | No rows → `neutral`, confidence=0.20 |

Use in-memory SQLite with seeded `observations` (pattern from future parity tests).

### 6.2 `tests/test_l3_stage1_isolation.py`

| Test | Assertion |
|------|-----------|
| `test_catalog_no_price_on_l3` | All L3 series `is_price_series=0` |
| `test_vix_is_context_role` | `vix_context.layer_role == context` |
| `test_umcsent_is_primary_role` | `consumer_sentiment.layer_role == primary` |

### 6.3 `tests/test_l3_stage1_ingest.py`

| Test | Assertion |
|------|-----------|
| `test_csv_map_includes_l3_series` | `CSV_SERIES` keys contain both new ids |
| `test_snapshot_l3_active` | After build, latest snapshot L3 `active==true`, `phase!=placeholder` |

### 6.4 Manual verification dates (document, not automated gate)

| Date | Expected L3 phase (approx) | Notes |
|------|---------------------------|-------|
| 2009-03-31 | `fear` or `caution` | GFC low sentiment |
| 2021-04-30 | `optimism` or `euphoria` | Post-COVID stimulus peak |
| 2026-06-23 | TBD after ingest | Latest calendar |

---

## 7. Risks

| ID | Risk | Likelihood | Impact | Mitigation |
|----|------|------------|--------|------------|
| G-1 | **L3/L2 redundancy** — UMCSENT correlates with macro mood | Medium | Snapshot noise | Document; `report range` shows L2 vs L3 phases; no gate in 2B-1 |
| G-2 | **Monthly staleness** — L3 flag `stale` most days | High | Operator confusion | Health report explains monthly cadence; staleness from UMCSENT only |
| G-3 | **Single-source fragility** — one primary until Stage 2 | Medium | Low confidence cap (0.65) | `stage: 2B-1` in state_data; Stage 2 adds AAII/COT |
| G-4 | **VIX accidentally drives phase** | Low | Architecture breach | Code review + `test_vix_does_not_drive_phase`; `vix_phase_driving: false` in config |
| G-5 | **UMCSENT vs L2 both monthly** | Medium | Perceived duplication | L3 = survey psychology; L2 = growth rules on UNRATE/CPI/INDPRO — different estimators |
| G-6 | **Full snapshot rebuild time** | Low | ~3s (10k rows) | Same as Step E; acceptable |
| G-7 | **Threshold arbitrariness** | High | Low trust | Frozen in yaml + this doc; no holdout tuning in Stage 1 |
| G-8 | **Migration 006 on existing DBs** | Low | `db init` needed | Document in PHASE_2B_STATUS |
| G-9 | **FRED CSV unavailable** | Medium | Ingest gap | Same fallback pattern as L1/L2; health shows missing observations |

---

## 8. Implementation order (when coding begins)

| Step | Task | Verify |
|------|------|--------|
| G1 | Migration 006 + seed `layer_role` | `db init`; catalog has 10 series |
| G2 | `series_catalog.yaml` + `fred_csv` entries | — |
| G3 | `layers.yaml` L3 rules | — |
| G4 | `estimate_l3` implementation | unit tests pass |
| G5 | Composer + report + status updates | L3 active in snapshot |
| G6 | Full pipeline ingest → report | `report health` HEALTHY/DEGRADED |
| G7 | `docs/PHASE_2B_STATUS.md` Stage 1 complete | — |

**Estimated touch:** ~12 files modified, ~4 files created, 0 `mve/` changes.

---

## 9. Stage 2 preview (not in Step G scope)

When approved:

- Add `aaii_sentiment`, `cot_spx_net_spec` to catalog + ingest
- Extend `estimate_l3` rules per `PHASE_2B_L3_PSYCHOLOGY_PLAN.md` §5
- Raise confidence cap to `0.80`
- Optional: regime classifier uses L3

---

## 10. Approval record

| Decision | Value |
|----------|-------|
| Approach | D) blended tiered |
| Stage 1 primary | FRED `UMCSENT` |
| Stage 1 context | FRED `VIXCLS` (non-driving) |
| Stage 2 deferred | AAII, COT |
| Excluded | Fear & Greed, news NLP, forecasts, trading, learning |
| `mve/` | Do not touch |

**Next action after this plan:** Implement Step G1–G7 on approval to code.
