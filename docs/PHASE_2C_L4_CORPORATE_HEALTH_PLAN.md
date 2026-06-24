# Phase 2C Plan — L4 Corporate / Business Health

**Status:** Planning — **H0 complete** (`docs/PHASE_2C_H0_VERIFICATION.md`); Step H pending approval  
**Authority:** `docs/ARCHITECTURE.md`, `docs/LAYER_DEFINITIONS.md`, `docs/DATA_SOURCES.md`, Rule **F1**, Rule **L4-A**, Phase 2A/2B UMSM platform  
**Scope:** Define L4 before code. Does not modify `mve/`, L1/L2/L3/L6 logic, or add forecasts/trading.

---

## Rule L4-A (permanent — business activity only)

> **L4 = business activity only.**  
> No prices, valuations, analyst estimates, forecasts, or proprietary data.

| Allowed | Forbidden |
|---------|-----------|
| Production indices (INDPRO) | Stock prices, OHLCV, returns |
| Capacity utilization (TCU) | P/E, EV/EBITDA, market cap |
| Free public business surveys (optional, Stage 2+) | Analyst EPS, price targets, revisions |
| FRED macro **activity** proxies | FMP, FactSet, Bloomberg, paid feeds |
| | Forecasts, nowcasts as inputs |
| | Proprietary / scraped-only without public CSV |

This rule applies to **all L4 stages** unless explicitly revised in a new phase document.

---

## Rule F1 (locked for core layers)

> **All core UMSM layers must use free, public, repeatable, historically available data.**

| Criterion | L4 Stage 1 requirement |
|-----------|------------------------|
| Free | FRED public CSV/API only |
| Public | No paywalls, no proprietary feeds |
| Repeatable | Same ingest path as L1/L2/L3 (`umsm ingest`) |
| Historical | Backfill to `1986-01-01` where series exists |
| Non-price | No OHLCV, P/E, analyst targets, earnings estimate APIs |

---

## Executive summary

L4 answers: **Are businesses healthy?** — broad corporate/business **activity and operating conditions**, not stock valuation.

**Stage 1 (proposed Step H):** Activate L4 with **two phase-driving FRED cores** plus one **optional confidence** series:

1. **Industrial Production** (`INDPRO`) — already ingested for L2; L4 reads same observations with **different transforms** (YoY / activity trend). **Required for phase.**
2. **Capacity Utilization** (`TCU`) — new catalog entry, L4 primary. **Required for phase.**
3. **Small Business Optimism** (NFIB) — **optional confidence booster only**; **not required for phase**. H0: **not on FRED public CSV** (`BUSOPINUM` → 404). Deferred to **Stage 2** (manual CSV archive or alternate free series).

**Phase sufficiency:** **INDPRO + TCU alone** determine `corporate_health_phase`. NFIB (when available) increases confidence only.

**No L2 logic changes.** INDPRO remains catalog-owned by L2; L4 cross-reads via shared `observations` + `series_layer_map` role `activity` (see §3).

**Recommendation:** **Proceed with Step H** — H0 verified TCU and INDPRO; NFIB absence does not block (see `docs/PHASE_2C_H0_VERIFICATION.md`).

---

## 1. L4 purpose

### Core question

**Are businesses healthy?** — Is the corporate/production sector expanding, operating near capacity, and confident — independent of equity prices?

### What L4 measures (Stage 1)

| Dimension | Meaning | Stage 1 proxy |
|-----------|---------|---------------|
| **Production activity** | Real output of business sector | INDPRO level, YoY % change |
| **Operating slack** | How fully capacity is used | TCU level vs long-run norm |
| **Business confidence** | Forward-looking business mood | NFIB optimism — **optional confidence only** (Stage 2+) |

### What L4 does **not** measure (explicit exclusions)

| Excluded | Belongs to |
|----------|------------|
| Stock prices, returns, P/E, market cap | **L6 only** (R1) |
| Analyst EPS, revisions, price targets | Deferred / forbidden |
| FMP / FactSet earnings feeds | Paid — violates F1 |
| Unemployment, CPI, broad macro growth rules | **L2** (unchanged) |
| Credit spreads, NFCI | **L1** |
| Consumer sentiment | **L3** |

### Independence from other layers

| Layer | Relationship to L4 |
|-------|-------------------|
| **L1** | Credit conditions affect firms; L4 does **not** read L1 state or credit series |
| **L2** | Macro growth (UNRATE, CPI, INDPRO mom); L4 uses INDPRO for **sector health**, not unemployment logic — **overlap documented**, estimators stay separate |
| **L3** | Psychology / positioning; no shared primaries in Stage 1 |
| **L5** | Will read L4 state later; L4 does not read L5 |
| **L6** | Price symptom; L4 never reads SPX |

LAYER_DEFINITIONS notes L2↔L4 entanglement (macro drives earnings). Stage 1 accepts **correlated inputs** with **distinct rules and field names**; redundancy is reported, not hidden.

---

## 2. Proposed L4 state enum

**Field:** `corporate_health_phase` (replaces placeholder `fundamentals_phase` in `config/layers.yaml`)

| Phase | Meaning | Typical conditions |
|-------|---------|-------------------|
| `deteriorating` | Sharp contraction in activity / very weak utilization | INDPRO YoY deeply negative; TCU low and falling |
| `weak` | Below-trend activity or slack rising | Negative YoY or TCU below long-run average |
| `stable` | Near trend, normal utilization | Mixed or mid-range indicators |
| `strong` | Above-trend activity, tight capacity | Positive YoY, TCU elevated |
| `exceptional` | Rare boom — very high utilization + strong production | TCU very high **AND** INDPRO YoY strong (no optimism required) |

**Values array:**

```yaml
l4:
  status: "active"
  field: "corporate_health_phase"
  values: ["deteriorating", "weak", "stable", "strong", "exceptional"]
```

Evaluation order: **deteriorating → exceptional → weak → strong → stable** (extremes first, mirrors L1/L3).

---

## 3. Data sources (Stage 1)

### 3.1 Phase-driving series (required)

| `series_id` | FRED | Catalog `primary_layer` | `layer_role` | Frequency | Release lag | Rule F1 | Phase |
|-------------|------|-------------------------|--------------|-----------|-------------|---------|-------|
| `indprod` | `INDPRO` | **L2** (existing) | `activity` for L4 | monthly | 20d | ✅ H0 verified | **Required** |
| `capacity_util` | `TCU` | **L4** | `primary` | monthly | 20d | ✅ H0 verified | **Required** |

### 3.2 Optional confidence series (not required for phase)

| `series_id` | FRED | Catalog `primary_layer` | `layer_role` | Frequency | Rule F1 | Phase |
|-------------|------|-------------------------|--------------|-----------|---------|-------|
| `business_optimism` | — (NFIB) | **L4** | `confidence` | monthly | ❌ Not on FRED | **Confidence only** |

**H0 result (NFIB):** `BUSOPINUM` and related ids (`BUSOPIN`, `NFIB`, `NFIBOPT`, …) return **404** on FRED public CSV. NFIB distributes via proprietary API — **not Step H ingest**. Stage 2 may add manual CSV bootstrap (AAII pattern) or alternate free FRED business-sentiment series if identified.

**INDPRO cross-layer policy (no L2 changes):**

- `config/series_catalog.yaml`: `indprod` stays `primary_layer: L2`.
- Add `series_layer_roles` in YAML (or DB map) documenting L4 read access:

```yaml
  indprod:
    fred_id: "INDPRO"
    primary_layer: "L2"
    layer_roles:
      L2: primary
      L4: activity    # read-only for L4 estimator; L2 rules unchanged
```

- L4 estimator reads `observations WHERE series_id='indprod'` — **no duplicate ingest row**.

**Do not use in Stage 1:** NFIB proprietary API (`api.nfib-sbet.org`) — registration/ToS; violates repeatable FRED ingest path.

### 3.3 Explicitly avoided

| Source | Reason |
|--------|--------|
| Stock prices / valuation ratios | L6 / forbidden |
| FMP, FactSet, Bloomberg earnings | Paid / F1 violation |
| Corporate profits `CP` alone | Quarterly, overlaps L2 macro; optional **Stage 2** supplement only |
| Default rates, HY OAS | L1 credit |
| Fear & Greed, VIX | L3 context |
| More than 2 phase-driving primaries | Keep L4 broad and simple; optimism is optional |

### 3.4 Ingest path

Same as existing layers: `umsm ingest` → FRED API or public CSV fallback (`fred_csv.py` entry for `capacity_util` only in Stage 1). `indprod` already present after ingest. `business_optimism` — **no ingest in Stage 1**.

---

## 4. Minimal scoring logic (frozen at Step H approval)

Rule-based only. **No ML. No tuning on holdout.**

### 4.1 Inputs

| Key | Source | Computation |
|-----|--------|-------------|
| `indprod_yoy_pct` | `indprod` | `(level[t] / level[t-12mo] - 1) * 100` |
| `indprod_mom_3m` | `indprod` | 3-month change in index level |
| `tcu_level` | `capacity_util` | Latest level ≤ as_of |
| `tcu_delta_3m` | `capacity_util` | 3-month change |
| `business_optimism` | `business_optimism` | Latest level (optional; confidence boost only) |

Point-in-time: `release_date <= as_of` (same as L1/L2/L3).

**Phase rule:** Uses `indprod_yoy_pct`, `indprod_mom_3m`, `tcu_level`, `tcu_delta_3m` only. `business_optimism` is **never** a conjunct in phase rules.

### 4.2 Thresholds (initial — pre-registered)

```yaml
l4:
  lookback_months: 12
  phase_series: ["indprod", "capacity_util"]
  confidence_series: ["business_optimism"]   # optional; Stage 2+
  rules:
    deteriorating:
      indprod_yoy_max: -3.0
      tcu_level_max: 72.0
      logic: "indprod_yoy <= yoy_max OR (tcu_level <= tcu_max AND tcu_delta_3m < 0)"
    exceptional:
      indprod_yoy_min: 4.0
      tcu_level_min: 80.0
      logic: "indprod_yoy >= yoy_min AND tcu_level >= tcu_min"
    weak:
      indprod_yoy_max: 0.0
      tcu_level_max: 76.0
      logic: "indprod_yoy <= yoy_max OR tcu_level <= tcu_max"
    strong:
      indprod_yoy_min: 2.0
      tcu_level_min: 78.0
      logic: "indprod_yoy >= yoy_min OR tcu_level >= tcu_min"
    default: "stable"
```

### 4.3 Confidence

```
core_present = count(non-null among: indprod_yoy, tcu_level)   # max 2
confidence = 0.35 + 0.175 * core_present
if business_optimism present:
    confidence += 0.15
confidence = min(confidence, 0.80)
```

| Cores present | Optimism | Confidence |
|---------------|----------|------------|
| 0 | — | 0.20 (phase = `stable`) |
| 1 | — | ~0.53 |
| 2 | no | **0.70** (Stage 1 max) |
| 2 | yes | **0.80** (Stage 2 max) |

NFIB increases confidence when present; **never** gates phase assignment.

### 4.4 `state_data` shape

```json
{
  "layer": "L4",
  "status": "active",
  "field": "corporate_health_phase",
  "phase": "stable",
  "confidence": 0.63,
  "staleness_hours": 720.0,
  "inputs": {
    "indprod_yoy_pct": 1.2,
    "indprod_mom_3m": 0.4,
    "tcu_level": 77.5,
    "tcu_delta_3m": -0.2,
    "business_optimism": 98.0
  },
  "cross_layer_reads": ["indprod"],
  "stage": "2C-1",
  "estimator_version": "v1-rules-l4-stage1"
}
```

---

## 5. Staleness rules

Per `DATA_SOURCES.md` L4 defaults:

| Condition | `staleness_map` flag |
|-----------|----------------------|
| Newest primary < 45 days | `ok` |
| 45–100 days | `stale` |
| > 100 days or missing | `missing` |

**Driver:** max age across **phase-driving** series (`capacity_util` and latest `indprod` observation used). Optional `business_optimism` does not affect staleness in Stage 1.

Monthly series will often show `stale` between releases — expected; `report health` must explain monthly cadence (same pattern as L3 UMCSENT).

**Release lags (conservative):**

| Series | `release_lag_days` |
|--------|-------------------|
| `indprod` | 20 (existing) |
| `capacity_util` | 20 |
| `business_optimism` | 5 (Stage 2 only) |

---

## 6. Risks

| ID | Risk | Likelihood | Impact | Mitigation |
|----|------|------------|--------|------------|
| R-L4-1 | **INDPRO shared with L2** — correlated states | High | Redundancy noise | Different transforms/rules; `report range` shows L2 vs L4 phases; read-only cross-layer read |
| R-L4-2 | **INDPRO / TCU collinearity** | High | Double-counting activity | Only 3 indicators; exceptional requires both; monitor \|ρ\| in health report |
| R-L4-3 | **Monthly staleness** | High | Operator confusion | Document in health report; flags not failures |
| R-L4-4 | **NFIB not on FRED** | **Confirmed (H0)** | No optimism confidence boost | Stage 1: 2-core phase + 0.70 max confidence; Stage 2: manual CSV or alternate series |
| R-L4-5 | **L4 feels like L2** | Medium | Trust / clarity | Naming: `corporate_health_phase`; docs stress business sector not macro unemployment |
| R-L4-6 | **Threshold arbitrariness** | High | Low credibility | Freeze in yaml + this doc; no holdout tuning in 2C-1 |
| R-L4-7 | **Quarterly gap if CP added later** | Low | Staleness spikes | Defer `CP` to Stage 2 |
| R-L4-8 | **Catalog / role complexity** | Medium | Implementation bugs | YAML `layer_roles`; tests for L4 reading indprod without owning catalog primary |
| R-L4-9 | **Snapshot regression** | Low | Breaks 2A artifact | Rebuild snapshots; L4 `active: true` in composer |
| R-L4-10 | **F1 violation creep** | Medium | Architecture breach | No FMP; review checklist in Step H PR |

---

## 7. Files to create / modify (Step H — when approved)

### 7.1 Create

| File | Purpose |
|------|---------|
| `docs/PHASE_2C_STEP_H_PLAN.md` | Implementation checklist (mirror Step G) |
| `docs/PHASE_2C_STATUS.md` | Stage tracker |
| `umsm/layers/l4.py` | Replace placeholder estimator |
| `tests/test_l4_stage1_estimator.py` | Fixed-date phases |
| `tests/test_l4_stage1_isolation.py` | No price on L4; indprod cross-read |
| `tests/test_l4_stage1_ingest.py` | TCU in CSV map |

### 7.2 Modify

| File | Change |
|------|--------|
| `config/series_catalog.yaml` | Add `capacity_util`; document `indprod` L4 activity role; reserve `business_optimism` for Stage 2 |
| `config/layers.yaml` | Replace L4 placeholder with Stage 1 rules |
| `umsm/ingest/fred_csv.py` | Add TCU CSV entry only (Stage 1) |
| `umsm/snapshot/composer.py` | `LAYER_ACTIVE["L4"] = ("active", True)` |
| `umsm/layers/engine.py` | L4 estimator version; latest L4 in summary |
| `umsm/snapshot/report.py` | L4 phase counts; health L4 staleness; stub = L5 only |
| `umsm/cli/status.py` | Latest L4; L5 stub only |
| `docs/PHASE_2_STATUS.md` | Link Phase 2C |

### 7.3 Optional DB

| Migration | Purpose | Required? |
|-----------|---------|-----------|
| `007_series_layer_roles.sql` | JSON/text `layer_roles` column OR junction table | **If** YAML-only map insufficient |
| None | Reuse `layer_role` + shared `series_id` | **Preferred** — no migration if L4 reads `indprod` by id |

### 7.4 Do not modify

| Path | Rule |
|------|------|
| `mve/**` | Frozen |
| `umsm/layers/l1.py`, `l2.py`, `l3.py`, `l6.py` | Frozen |
| L2 `config/layers.yaml` block | Frozen |
| Forecast / learning / trading code | Forbidden |

### 7.5 CLI (unchanged surface)

```powershell
python -m umsm db init      # if migration 007 added
python -m umsm ingest
python -m umsm layers build
python -m umsm snapshot build
python -m umsm report latest
python -m umsm report health
```

---

## 8. Tests (Step H)

| Test | Assertion |
|------|-----------|
| `test_deteriorating_phase` | Low INDPRO YoY + low TCU → `deteriorating` |
| `test_exceptional_phase` | High YoY + high TCU → `exceptional` (no optimism) |
| `test_stable_default` | Mid-range inputs → `stable` |
| `test_indprod_cross_read` | L4 reads `indprod` observations; catalog primary_layer still L2 |
| `test_no_price_on_l4` | All L4-owned series `is_price_series=false` |
| `test_l2_unchanged` | Fixed dates: L2 phase identical before/after L4 activation |
| `test_snapshot_l4_active` | Latest snapshot L4 `active==true`, `phase!=placeholder` |
| `test_nfib_optional` | Phase unchanged without optimism; confidence +0.15 when optimism present |

---

## 9. Should Step H proceed?

### Recommendation: **Yes — proceed with Step H (2-core Stage 1)**

| Factor | Assessment |
|--------|------------|
| Rule F1 | ✅ TCU + INDPRO on FRED public CSV (H0 verified) |
| Rule L4-A | ✅ Activity-only sources; no prices/valuations/forecasts |
| Architecture fit | ✅ Matches LAYER_DEFINITIONS L4 scope at aggregate level |
| Platform fit | ✅ Same ingest → layers → snapshot pipeline as L3 Step G |
| Complexity | ✅ Low — 1 new estimator, 1 new series, 1 cross-read |
| L2 safety | ✅ L2 logic and thresholds untouched; INDPRO read-only for L4 |
| NFIB | ⚠️ Not on FRED — **does not block**; confidence boost deferred to Stage 2 |
| User constraints | ✅ INDPRO+TCU sufficient; NFIB optional confidence only |

### Conditions before coding

1. ~~**H0:** Verify FRED series ids~~ ✅ **Done** — see `docs/PHASE_2C_H0_VERIFICATION.md`.
2. **Freeze** thresholds from §4.2 in `config/layers.yaml` before first `layers build`.
3. **Approve** `corporate_health_phase` field rename vs keeping `fundamentals_phase`.
4. **Accept** INDPRO/L2 overlap as documented redundancy (no ρ gate in 2C-1).

### Suggested Step H sequence

| Step | Task |
|------|------|
| H0 | FRED id verification | ✅ Complete |
| H1 | Catalog + `fred_csv` TCU entry |
| H2 | `layers.yaml` + `estimate_l4` |
| H3 | Composer / report / status |
| H4 | Tests + full pipeline rebuild |
| H5 | `PHASE_2C_STATUS.md` complete |

**Do not block Step H** on NFIB — phase is fully determined by INDPRO + TCU.

---

## 10. References

- `docs/LAYER_DEFINITIONS.md` — Layer 4: Companies
- `docs/DATA_SOURCES.md` — L4 T0 (`CP`, corporate debt); staleness L4
- `docs/PHASE_2B_STEP_G_PLAN.md` — Template for staged layer activation
- `config/series_catalog.yaml` — `indprod` (L2), L4 placeholder
- `config/layers.yaml` — L4 placeholder block
- `docs/PHASE_2C_H0_VERIFICATION.md` — TCU / INDPRO / NFIB H0 results
- Phase 2B complete: `docs/PHASE_2B_STATUS.md`
