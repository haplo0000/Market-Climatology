# Phase 2B Plan — L3 Psychology Layer

**Status:** Planning only — no implementation  
**Authority:** `docs/ARCHITECTURE.md`, `docs/LAYER_DEFINITIONS.md`, `docs/DATA_SOURCES.md`, Phase 2A `umsm/` platform  
**Scope:** Define L3 before code. Does not modify `mve/`, Phase 2A logic, or add forecasts/trading.

---

## Executive summary

L3 Psychology models **participant beliefs, risk appetite, and positioning** — distinct from credit/macro (L1/L2), fundamentals (L4), cross-layer quant structure (L5), and price symptom (L6). Phase 2B replaces the L3 **placeholder** in `config/layers.yaml` with a **rule-based, survey/positioning-first** estimator using **free-tier T0 sources**, with **VIX and other price-derived series relegated to context-only** per `DATA_SOURCES.md` R4.

**Recommended T0 approach:** **D) Blended, tiered** — primary drivers = **AAII + CFTC COT** (option C core), plus **FRED `UMCSENT`** as a stable free supplement; **VIX** ingested as **context only**, never as primary L3 input. Defer CNN Fear & Greed, news NLP, and fragile scrapers to T1/T2.

---

## 1. Purpose of L3

### What psychology measures

L3 estimates the **collective mood and positioning** of market participants:

| Dimension | Meaning | Examples in data |
|-----------|---------|------------------|
| **Sentiment level** | Fear vs greed vs complacency | AAII bull/bear spread, consumer sentiment |
| **Risk appetite** | Willingness to hold risky assets | COT net speculative equity exposure |
| **Positioning stress** | Crowding, deleveraging risk | COT extremes, margin (T1) |
| **Narrative dominance** | Which story drives behavior | Deferred to T2+ (NLP) |

L3 answers: *"How are participants positioned and feeling, independent of what credit conditions (L1) or GDP prints (L2) say?"*

### Why L3 is independent from other layers

| Layer | L3 must not duplicate |
|-------|------------------------|
| **L1** Money & Credit | NFCI, spreads, yield curve — **financial conditions**, not survey mood |
| **L2** Macroeconomics | Unemployment, CPI, industrial production — **real-economy outcomes** |
| **L4** Companies | Earnings, leverage, profits — **fundamental corporate health** |
| **L5** Quantitative | Cross-layer coherence — **reads layer states**, not raw sentiment feeds |
| **L6** Technical | SPX OHLCV, SMA structure — **price symptom only** (R1: price L6-only) |

**Independence rules (locked):**

1. L3 inputs must not be raw OHLCV or returns (`is_price_series = false` for all L3 catalog entries).
2. Implied-vol indices (VIX) may appear as **context** in `state_data.inputs` but **must not alone determine** `psychology_phase` at T0.
3. L3 state is estimated from **its own observations** with point-in-time `release_date` filtering (same pattern as L1/L2 in Phase 2A).
4. L6→L3 feedback is modeled in the **interaction graph** (seed edge exists); L3 does not read L6 state during estimation in Phase 2B.

**Time-scale note (from LAYER_DEFINITIONS):** L3 may move **faster** than L1/L2 in dislocations. That is a research finding, not a reason to ingest price into L3.

---

## 2. Candidate data sources

| Source | Data | Frequency | Cost | Ingest path | Overlap risk |
|--------|------|-----------|------|-------------|--------------|
| **AAII Sentiment Survey** | % Bull / Bear / Neutral | Weekly (Thu) | Free (website) | CSV/scrape or manual archive | Low vs L1/L2; moderate vs retail price chasing |
| **CFTC Commitments of Traders** | Net non-commercial SPX futures positioning | Weekly (Fri lag) | Free (public CSV) | `cot.cftc.gov` CSV | Low — positioning, not spot price |
| **FRED `UMCSENT`** | Univ. of Michigan consumer sentiment | Monthly | Free API/CSV | Existing FRED ingest | Moderate vs L2 (macro mood) — label as **survey**, not macro growth |
| **FRED `VIXCLS`** | CBOE implied vol index | Daily | Free API/CSV | FRED ingest | **High vs L6** — context only |
| **FRED equity put/call** | CBOE equity P/C (if series stable) | Daily | Free | FRED ingest | **High vs L6** — context only |
| **CNN Fear & Greed Index** | 0–100 composite (7 sub-indices) | Daily | Free (no official API) | **Scrape** — fragile | **High** — includes market momentum, VIX, junk bond demand |
| **Investors Intelligence** | Advisor bull/bear | Weekly | Paid | Defer | Low overlap, paid |
| **FINRA margin debt** | Leverage proxy | Monthly | Free | FRED / FINRA | Moderate lag |
| **ICI fund flows** | Equity/bond flows | Weekly | Free | Manual/API varies | Moderate |
| **News sentiment (RavenPack, etc.)** | NLP scores | Daily | Expensive | Defer Phase 5+ | N/A at T0 |
| **Google Trends** | Search interest | Daily | Free API | T2 optional | Noisy proxy |
| **Retail options flow** | GEX, dark pool | Daily | Paid | Defer | Price-adjacent |

### Free / low-cost alternatives worth tracking

| Alternative | Role | Notes |
|-------------|------|-------|
| FRED `UMCSENT` | Primary supplement | Stable, long history, no scrape |
| FRED `STLFSI4` / stress indices | Not L3 | Belongs L1, not psychology |
| CBOE SKEW (FRED if available) | Context | Tail-risk; T1 |
| Wikipedia / archive AAII | Backfill | Manual CSV bootstrap for history |

---

## 3. T0 acceptable sources

### T0 primary (state-driving)

| Source | Series ID (proposed) | `primary_layer` | Rationale |
|--------|----------------------|-----------------|-----------|
| AAII Sentiment | `aaii_sentiment` | L3 | Core survey; participant beliefs |
| CFTC COT — S&P 500 futures | `cot_spx_net_spec` | L3 | Positioning; non-price |
| FRED UMCSENT | `consumer_sentiment` | L3 | Free, auditable, long history |

**Minimum to exit placeholder:** at least **two** of three primaries present (AAII + COT preferred; UMCSENT breaks ties).

### T0 context (logged, not state-driving)

| Source | Series ID | Role | Rule |
|--------|-----------|------|------|
| FRED VIXCLS | `vix_context` | `context` | Stored; surfaced in `inputs`; cannot flip phase alone |

Context series require `series_layer_map` or catalog field `layer_role: context` (see §7 DB).

### T0 rejected or deferred

| Source | Verdict | Reason |
|--------|---------|--------|
| **CNN Fear & Greed** | **T1 / unreliable** | No official API; scrape ToS risk; composite embeds price momentum |
| **Put/call ratio** | **T1 context** | Price/options-derived; overlap L6 |
| **News sentiment** | **T2+** | Cost, NLP pipeline, reproducibility |
| **Social media** | **T3** | Noise, compliance |
| **Any OHLCV / SPX returns** | **Forbidden** | R1 — L6 only |

### Reliability labels

| Label | Sources |
|-------|---------|
| **Reliable T0** | FRED (`UMCSENT`, `VIXCLS`), CFTC COT CSV |
| **Fragile T0** | AAII (scrape/HTML; no stable API) — **mitigate with manual CSV fallback + health check** |
| **Unreliable / defer** | CNN FGI, unofficial put/call scrapers, news APIs |

---

## 4. Proposed L3 state enum

Replace placeholder `psychology_phase: placeholder` with a **five-value** enum aligned to fear/greed cycle language:

| Phase | Meaning | Typical conditions |
|-------|---------|-------------------|
| `fear` | Extreme risk-off, panic, capitulation | High bear %, low net spec, weak UMCSENT |
| `caution` | Risk-off but not extreme | Bear > bull, negative positioning trend |
| `neutral` | Balanced or mixed signals | No dominant survey/positioning extreme |
| `optimism` | Risk-on, constructive | Bull > bear, positive positioning |
| `euphoria` | Complacent greed, crowded long | Very high bull %, extreme net long COT |

**Field name (unchanged):** `psychology_phase` per `config/layers.yaml`.

**Values array:**

```yaml
l3:
  field: "psychology_phase"
  values: ["fear", "caution", "neutral", "optimism", "euphoria"]
```

**State vector (stored in `layer_states.state_data` JSON):**

```json
{
  "layer": "L3",
  "field": "psychology_phase",
  "phase": "caution",
  "status": "active",
  "confidence": 0.65,
  "staleness_hours": 120.0,
  "inputs": {
    "aaii_bull_pct": 28.5,
    "aaii_bear_pct": 42.1,
    "aaii_spread": -13.6,
    "cot_net_spec_pct_oi": 0.12,
    "consumer_sentiment": 67.4,
    "vix_context": 18.2
  },
  "context": {
    "vix_context": { "value": 18.2, "role": "context", "used_for_phase": false }
  }
}
```

---

## 5. Proposed scoring logic

Rule-based only (mirror MVE 1.3 / L1 style). **Thresholds frozen in `config/layers.yaml` before first backfill.**

### Inputs (T0)

| Input key | Source | Transform |
|-----------|--------|-----------|
| `aaii_spread` | AAII | `bull_pct - bear_pct` (latest survey ≤ as_of) |
| `aaii_bull_pct` | AAII | Level for euphoria gate |
| `cot_net_spec` | COT | Net non-commercial contracts (SPX futures) |
| `cot_net_spec_pct_oi` | COT | Net spec / open interest (normalized) |
| `cot_zscore_52w` | COT | Rolling z-score vs 52-week window (optional T0) |
| `consumer_sentiment` | FRED UMCSENT | Level |
| `umcsent_delta_3m` | FRED UMCSENT | 3-month change |
| `vix_context` | FRED VIXCLS | Context only |

### Thresholds (initial — subject to pre-registration, not tuning on holdout)

```yaml
l3:
  rules:
    fear:
      aaii_spread_max: -20
      aaii_bear_pct_min: 50
      cot_net_spec_pct_oi_max: -0.05
      logic: "aaii_spread <= spread_max OR (bear_pct >= bear_min AND cot_net_spec_pct_oi <= oi_max)"
    euphoria:
      aaii_spread_min: 20
      aaii_bull_pct_min: 45
      cot_net_spec_pct_oi_min: 0.15
      logic: "aaii_spread >= spread_min AND bull_pct >= bull_min"
    optimism:
      aaii_spread_min: 5
      cot_net_spec_pct_oi_min: 0.0
      logic: "aaii_spread >= spread_min OR cot_net_spec_pct_oi >= oi_min"
    caution:
      aaii_spread_max: -5
      umcsent_delta_3m_max: -5.0
      logic: "aaii_spread <= spread_max OR umcsent_delta_3m <= delta_max"
    default: "neutral"
```

**Evaluation order (priority):** `fear` → `euphoria` → `caution` → `optimism` → `neutral` (extremes first, same pattern as L1 contraction before late_cycle).

### Confidence

Mirror L1 partial-input pattern:

```
present = count(non-null primary inputs among: aaii_spread, cot_net_spec_pct_oi, consumer_sentiment)
confidence = 0.35 + 0.45 * (present / 3)
```

- All three primaries present: max **0.80**
- AAII only (COT lag week): **~0.50**
- No primaries: phase = `neutral`, confidence **0.20**, staleness flag `missing`

### Staleness

Per `DATA_SOURCES.md`:

| Condition | `staleness_map` flag |
|-----------|----------------------|
| AAII or COT < 7 days old | `ok` |
| 7–14 days | `stale` |
| > 14 days or missing | `missing` / `invalid` |

Use **oldest primary input** age (max staleness across AAII, COT, UMCSENT), same as L1 max across NFCI/credit/yield.

**Release lag:**

| Source | `release_lag_days` (conservative) |
|--------|-----------------------------------|
| AAII | 1 (survey Thu → available Fri) |
| COT | 3 (Fri report, CFTC publication lag) |
| UMCSENT | 20 (monthly macro release pattern) |

### Regime interaction

L3 phase feeds existing snapshot `regime` classifier only via **L1+L2** today. Phase 2B **does not** change regime rules until L3 is validated; optional Phase 2B+ task: add L3 to regime in `umsm/snapshot/regime.py` (document only, not in initial implementation).

---

## 6. Risks

| ID | Risk | Likelihood | Impact | Mitigation |
|----|------|------------|--------|------------|
| R-L3-1 | **Sentiment overlaps L6 price** | High (VIX, FGI, P/C) | L3 collapses into price echo | VIX context-only; no price inputs; redundancy report vs L6 |
| R-L3-2 | **Sentiment overlaps L2 macro** | Medium (UMCSENT) | L3/L2 redundancy | UMCSENT is *survey*; document; monitor ρ in `report health` |
| R-L3-3 | **AAII scrape breakage** | High | Ingest fails | Manual CSV archive; health check; fail to partial confidence not silent wrong |
| R-L3-4 | **COT coverage** | Medium | Futures ≠ cash market | Document limitation; SPX futures as proxy only |
| R-L3-5 | **Lag vs lead** | High | Surveys lag crashes | Acknowledge in docs; no "L3 predicts price" claims in 2B |
| R-L3-6 | **ToS / licensing** | Medium (AAII scrape) | Legal/reliability | Prefer downloadable CSV; attribution; no redistribution of raw AAII |
| R-L3-7 | **Weekly vs daily calendar** | Medium | Stale L3 between surveys | Forward-fill with `release_date`; staleness flags honest |
| R-L3-8 | **Threshold arbitrariness** | High | Low trust | Pre-register thresholds in this doc + `layers.yaml`; no tuning on holdout in 2B |
| R-L3-9 | **Snapshot regression** | Low | Breaks 2A artifact | L3 `active: true` in composer; parity tests on snapshot shape |
| R-L3-10 | **Scope creep to forecasts** | Medium | Architecture drift | No forecast tables; L3 phase only in `layer_states` |

---

## 7. Implementation plan (when approved — not now)

### 7.1 Files to create

| File | Purpose |
|------|---------|
| `umsm/ingest/aaii.py` | AAII survey ingest (CSV primary, scrape fallback) |
| `umsm/ingest/cot.py` | CFTC COT CSV ingest (SPX futures) |
| `umsm/ingest/fred_l3.py` | UMCSENT + VIXCLS (or extend `fred_csv.py` series map) |
| `umsm/layers/l3.py` | Replace placeholder — rule estimator |
| `tests/test_l3_estimator.py` | Fixed-date phase tests |
| `tests/test_l3_isolation.py` | No price series on L3; VIX not phase-driving |
| `tests/test_l3_ingest.py` | Release-date point-in-time |
| `data/reference/aaii_sentiment.csv` | Optional manual backfill bootstrap (gitignored if ToS concern) |

### 7.2 Files to modify

| File | Change |
|------|--------|
| `config/series_catalog.yaml` | Add L3 series; `is_price_series: false` |
| `config/layers.yaml` | Replace L3 placeholder with rules/thresholds |
| `umsm/layers/engine.py` | L3 `status: active` in `LAYER_ACTIVE` |
| `umsm/snapshot/composer.py` | L3 `active: true`, remove placeholder |
| `umsm/ingest/engine.py` | Wire AAII/COT/L3 FRED |
| `umsm/cli/ingest.py` | Optional `--skip-aaii`, `--skip-cot` |
| `umsm/snapshot/report.py` | L3 in health + phase counts |
| `docs/PHASE_2_STATUS.md` | Phase 2B tracker |

**Do not modify:** `mve/`, L1/L2/L6 estimators, forecast/learning code.

### 7.3 DB changes

Phase 2A schema is sufficient for observations + layer_states. Optional:

| Migration | Purpose | Required? |
|-----------|---------|-----------|
| `006_series_layer_map.sql` | VIX `context` role on L3 | **Recommended** for R4 compliance |
| None | Observations table already supports new `series_id` | — |

No new tables required for minimum L3. `layer_isolation_violations` already exists for ingest guards.

### 7.4 CLI commands (proposed)

| Command | Action |
|---------|--------|
| `python -m umsm ingest` | Extended — includes AAII, COT, L3 FRED series |
| `python -m umsm layers build` | Rebuild with active L3 |
| `python -m umsm snapshot build` | Recompose all snapshots |
| `python -m umsm report health` | L3 staleness + redundancy vs L6 |
| `python -m umsm report latest` | Show L3 phase + inputs |

No new top-level command required; optional `python -m umsm ingest --skip-aaii` for degraded mode.

### 7.5 Tests

| Test | Assertion |
|------|-----------|
| `test_l3_fixed_dates` | Known AAII/COT inputs → expected phase |
| `test_l3_vix_context_only` | VIX extreme alone → phase unchanged from survey rules |
| `test_l3_no_price_catalog` | All L3 series `is_price_series=0`, `primary_layer_id=3` |
| `test_snapshot_has_active_l3` | `layer_states` JSON shows `active: true`, not placeholder |
| `test_l3_staleness` | Missing COT increases staleness, lowers confidence |
| `test_redundancy_l3_l6` | Report computes \|ρ\| between L3 phase encoding and L6 (read-only) |

### 7.6 Implementation sequence

1. Pre-register thresholds in `config/layers.yaml` (this plan → yaml, no code).
2. Add catalog entries + optional migration 006.
3. Implement COT + FRED UMCSENT ingest (reliable first).
4. Implement AAII ingest with CSV fallback.
5. Implement `estimate_l3` (port pattern from `l1.py`).
6. Rebuild layers → snapshots → verify reports.
7. Run redundancy / isolation tests; document in `docs/PHASE_2B_STATUS.md`.

---

## 8. Recommendation: A / B / C / D

| Option | Summary | Verdict |
|--------|---------|---------|
| **A) Fear & Greed only** | Single composite index | **Reject for T0** — scrape fragile, embeds price/momentum, violates spirit of R1/R4 |
| **B) VIX + put/call** | Daily vol/options sentiment | **Reject as primary** — price-derived; belongs L6 context or L3 context-only |
| **C) AAII/COT slower sentiment** | Surveys + positioning | **Accept as core** — matches `DATA_SOURCES.md` T0; most independent from L6 |
| **D) Blended approach** | Multiple sources combined | **Recommended** — tiered blend |

### Recommended: **D) Blended, tiered**

| Tier | Sources | Role |
|------|---------|------|
| **Primary (state)** | AAII + COT + FRED UMCSENT | Drive `psychology_phase` |
| **Context (logged)** | FRED VIXCLS | Explain/disagree; never sole driver |
| **Deferred T1** | Fear & Greed, put/call, margin debt | After T0 stable |
| **Deferred T2+** | News NLP, social, II survey | Cost/complexity |

**Why not A or B alone:** A is unreliable and price-contaminated; B duplicates L6 and confounds psychology with implied vol.

**Why not C alone:** UMCSENT adds a free, stable macro-sentiment anchor; COT+AAII alone leaves monthly gaps and US-retail-only bias. The blend keeps **independence from price** while improving coverage.

**Phase 2B exit criterion (proposed):** L3 `active` in SystemSnapshot; ≥2 primary sources ingested; `report health` shows 0 isolation violations; L3–L6 mean \|ρ\| documented (no gate yet).

---

## 9. Open decisions (require approval before code)

1. **AAII ingestion method:** official CSV archive vs scrape vs paid — default to **CSV archive + manual bootstrap**.
2. **COT contract:** S&P 500 futures only vs include 10Y notes positioning as secondary input.
3. **Migration 006:** add `series_layer_map` now vs `layer_role` column on `series_catalog`.
4. **Regime classifier:** update to use L3 in Phase 2B or defer to 2C.
5. **Backfill:** full 1986 calendar vs start when AAII/COT history available (AAII ~1987, COT varies).

---

## 10. References

- `docs/LAYER_DEFINITIONS.md` — Layer 3 Psychology
- `docs/DATA_SOURCES.md` — L3 T0/T1, R4 VIX context, staleness thresholds
- `docs/ARCHITECTURE.md` — layer isolation, SystemSnapshot primary artifact
- `config/layers.yaml` — current L3 placeholder (to be replaced)
- `umsm/snapshot/composer.py` — `LAYER_ACTIVE` map
- Phase 2A complete: `docs/PHASE_2_STATUS.md`

---

## 11. Approved staged implementation (Phase 2B)

| Stage | Scope | Plan |
|-------|-------|------|
| **Stage 1 (Step G)** | `UMCSENT` primary + `VIXCLS` context-only | `docs/PHASE_2B_STEP_G_PLAN.md` |
| **Stage 2** | AAII + CFTC COT | Deferred |

Open decisions §9 resolved for Stage 1: **migration 006 `layer_role` column**; regime unchanged; backfill from 1986 with monthly forward-fill.
