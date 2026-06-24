# Phase 2C H0 Verification — L4 Data Sources

**Date:** H0 complete  
**Method:** FRED public CSV (`fredgraph.csv?id=`) — same path as `umsm ingest` fallback  
**Backfill target:** `1986-01-01` per `config/umsm.yaml`

---

## 1. TCU (Capacity Utilization)

| Field | Result |
|-------|--------|
| FRED id | `TCU` |
| CSV status | **200 OK** |
| Full history | 1967-01-01 → 2026-05-01 |
| Observations (total) | 713 |
| Observations from 1986 | **485** |
| Latest value | 76.17 (2026-05-01) |
| Frequency | Monthly |
| Rule F1 | **PASS** — free, public, repeatable, long history |

**Verdict:** ✅ **Approved for L4 Stage 1** — new catalog entry `capacity_util`.

---

## 2. INDPRO (Industrial Production) — cross-read for L4

| Field | Result |
|-------|--------|
| FRED id | `INDPRO` |
| CSV status | **200 OK** |
| Full history | 1919-01-01 → 2026-05-01 |
| Observations from 1986 | **485** |
| Already ingested | Yes — `series_id: indprod`, `primary_layer: L2` |
| UMSM DB (current) | 485 rows (matches 1986 backfill) |

**Verdict:** ✅ **Approved for L4 cross-read** — no new ingest; L2 catalog owner unchanged.

---

## 3. NFIB / BUSOPINUM (Small Business Optimism)

| FRED id tested | CSV result |
|----------------|------------|
| `BUSOPINUM` | **404 Not Found** |
| `BUSOPIN` | 404 |
| `NFIB`, `NFIBOPT`, `NFIBOP`, `SBOPT`, `BOPTIM`, `OPTIM` | 404 |
| `BSCICP02USM665S` | 404 |

**NFIB Small Business Optimism Index is not published on FRED** as a downloadable public CSV series. NFIB distributes data via [nfib-sbet.org](https://www.nfib-sbet.org/) (separate API/ToS — not Rule F1 equivalent to FRED CSV).

| Field | Result |
|-------|--------|
| FRED public CSV | **NOT AVAILABLE** |
| Rule F1 via `umsm ingest` | **FAIL** for Stage 1 |
| Role in L4 | **Optional confidence booster only** — deferred to **Stage 2** (manual CSV archive or alternate free FRED business-sentiment series if identified) |

**Verdict:** ⚠️ **Not required for Step H.** INDPRO + TCU are sufficient for phase. NFIB does not block implementation.

---

## 4. Design decisions (H0 locked)

### 4.1 Phase-driving inputs (required)

| Input | Series | Required for phase |
|-------|--------|-------------------|
| Industrial production activity | `indprod` (INDPRO) | **Yes** |
| Capacity utilization | `capacity_util` (TCU) | **Yes** |
| NFIB optimism | — | **No** |

Phase is computed from **INDPRO YoY / momentum + TCU level / delta** only.

### 4.2 NFIB / business optimism (optional)

| Role | Behavior |
|------|----------|
| Phase | **Never required** — not used in `exceptional` conjunct |
| Confidence | +0.15 when optional series present (Stage 2+) |
| Stage 1 | Confidence max **0.70** with both cores; **0.80** if optional added later |

### 4.3 Permanent Rule L4-A (business activity only)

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

This rule is **permanent** for all L4 stages unless architecture is explicitly revised in a new phase document.

---

## 5. Step H proceed?

| Gate | Status |
|------|--------|
| TCU verified | ✅ |
| INDPRO verified (existing) | ✅ |
| NFIB on FRED | ❌ — not blocking |
| INDPRO + TCU sufficient | ✅ locked |
| Rule L4-A | ✅ locked |

**Recommendation:** **Proceed to Step H** with 2-core L4 (INDPRO cross-read + TCU ingest). NFIB optional confidence deferred to Stage 2.

---

## 6. References

- `docs/PHASE_2C_L4_CORPORATE_HEALTH_PLAN.md` — updated post-H0
- FRED CSV: `https://fred.stlouisfed.org/graph/fredgraph.csv?id=TCU`
- FRED CSV: `https://fred.stlouisfed.org/graph/fredgraph.csv?id=INDPRO`
