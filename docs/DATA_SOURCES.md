# Data Source Recommendations — UMSM V1

**Purpose:** Recommend data sources by layer, with cost, frequency, licensing, and priority tiers.

---

## Selection Criteria

| Criterion | Weight | Description |
|-----------|--------|-------------|
| Reliability | High | Consistent availability, minimal downtime |
| History | High | Sufficient depth for backtesting (10+ years preferred) |
| Frequency alignment | Medium | Matches layer's natural frequency |
| Cost | Medium | Free/low-cost preferred in Phases 2–4 |
| License clarity | High | Redistribution and storage permissions |
| API quality | Medium | Programmatic access, documentation |
| Revision handling | Medium | Source provides revision history (macro data) |
| **Layer purity** | **High** | **T0 price data is L6-only; no raw OHLCV for L1–L5** |

---

## Data Layer Assignment Rules (P0)

| Rule | Description |
|------|-------------|
| **R1** | Raw OHLCV and derived returns may be ingested only for **L6** at T0 |
| **R2** | L5 has **no T0 external data** in Phase 2 — stub/placeholder state only |
| **R3** | L5 (Phase 3+) reads **layer states** from L1–L4 and L6, not raw prices |
| **R4** | VIX and implied-vol series are **L3 context**, not primary L3 T0 (surveys/flows first) |
| **R5** | A series may map to multiple layers via `series_layer_map` with `role`: `primary` or `context` |

---

## Tier System

| Tier | Meaning | Phase |
|------|---------|-------|
| **T0** | Required for Phase 2 minimum viable | Phase 2 |
| **T1** | Required for Phase 3–4 quality | Phase 3–4 |
| **T2** | Enhances model depth | Phase 4–5 |
| **T3** | Advanced / alternative | Phase 5+ |

---

## Layer 1: Money & Credit

### T0 — Required

| Source | Data | Frequency | Cost | API | Notes |
|--------|------|-----------|------|-----|-------|
| **FRED** (Federal Reserve Economic Data) | Fed Funds rate, SOFR, yield curve (2Y, 10Y, 30Y), NFCI, HY OAS, IG OAS, M2, bank reserves, RRP | Daily–weekly | Free | REST (JSON) | Primary L1 source. Excellent history. |
| **FRED** | Fed balance sheet (WALCL), Treasury general account | Weekly | Free | REST | QT/QE tracking |

**FRED API:** `https://api.stlouisfed.org/fred/` — requires free API key.

### T1 — Phase 3–4

| Source | Data | Frequency | Cost | Notes |
|--------|------|-----------|------|-------|
| **FRED** | SLOOS (Senior Loan Officer Survey) | Quarterly | Free | Lending standards |
| **FRED** | TED spread, LIBOR-OIS (historical) | Daily | Free | Funding stress |
| **FRED** | Chicago Fed NFCI sub-components | Weekly | Free | Decompose financial conditions |
| **ECB Statistical Data Warehouse** | ECB rates, balance sheet, EUR credit | Daily+ | Free | European credit cycle |
| **BIS** | Credit-to-GDP gaps, debt service ratios | Quarterly | Free | Global credit cycle positioning |

### T2 — Enhancement

| Source | Data | Cost | Notes |
|--------|------|------|-------|
| **Bloomberg** (if available) | Real-time rates, CDS, repo | $$$ | Institutional; defer unless already subscribed |
| **Quandl/Nasdaq Data Link** | Various credit indices | Free–$$ | Supplement FRED gaps |
| **FRED** | Corporate bond yields by rating | Daily | Free | Credit curve shape |

### T3 — Advanced

| Source | Data | Notes |
|--------|------|-------|
| **Dealer positioning** (CFTC, 13F) | Treasury positioning | Phase 5+ |
| **Primary dealer surveys** | Fed desk surveys | Manual/scraped; low priority |
| **Private credit AUM trackers** | Cliffwater, etc. | Shadow banking visibility |

---

## Layer 2: Macroeconomics

### T0 — Required

| Source | Data | Frequency | Cost | Notes |
|--------|------|-----------|------|-------|
| **FRED** | Real GDP, CPI (headline + core), PCE, unemployment rate, initial claims, ISM Manufacturing PMI, retail sales | Monthly–quarterly | Free | Core macro set |
| **FRED** | Yield curve spreads (10Y-2Y, 10Y-3M) | Daily | Free | Recession indicator |

### T1 — Phase 3–4

| Source | Data | Frequency | Cost | Notes |
|--------|------|-----------|------|-------|
| **FRED** | JOLTS, average hourly earnings, labor force participation | Monthly | Free | Labor market depth |
| **FRED** | Industrial production, capacity utilization | Monthly | Free | Production cycle |
| **FRED** | Conference Board LEI | Monthly | Free | Leading indicator |
| **OECD** | Composite Leading Indicators (global) | Monthly | Free | Global macro context |
| **FRED** | Fiscal balance, government spending | Quarterly | Free | Fiscal impulse |

### T2 — Enhancement

| Source | Data | Notes |
|--------|------|-------|
| **Atlanta Fed GDPNow** | GDP nowcast | Real-time macro estimation |
| **NY Fed Nowcast** | GDP nowcast | Cross-validate nowcasts |
| **Cleveland Fed Inflation Nowcast** | CPI nowcast | Inflation nowcasting |
| **Trading Economics** | Global macro calendar | Event timing; API is paid |

### Data Quality Notes for L2

- **Revisions are material.** GDP initial prints are routinely revised 1–3%. Store `initial`, `first_revision`, `latest` values.
- **Seasonal adjustment** varies by source. Document whether data is SA or NSA.
- **Embargo periods.** Some data has release-time embargoes. Ingestion must respect release schedules to avoid look-ahead bias in backtesting.

---

## Layer 3: Psychology

### T0 — Required

| Source | Data | Frequency | Cost | Notes |
|--------|------|-----------|------|-------|
| **AAII** | Sentiment survey (bull/bear/neutral) | Weekly | Free (web) | Primary L3 T0; may need scraping |
| **CFTC COT** | Speculative positioning (S&P, bonds, gold, oil) | Weekly | Free | Futures positioning; primary L3 T0 |

### T1 — Phase 3–4

| Source | Data | Frequency | Cost | Notes |
|--------|------|-----------|------|-------|
| **FRED** | VIX (VIXCLS) | Daily | Free | **Context only** — price-derived; not L3 primary |
| **FRED** | MOVE index (bond vol) | Daily | Free | Fixed income fear; context |
| **FRED** | Equity put/call ratio (if available) | Daily | Free | Positioning proxy |
| **FINRA** | Margin debt | Monthly | Free | Leverage proxy |
| **ICI** | Mutual fund / ETF flows | Weekly | Free | Fund flow sentiment |

### T2 — Enhancement

| Source | Data | Notes |
|--------|------|-------|
| **CNN Fear & Greed Index** | Composite sentiment | Free; scraping required |
| **Investors Intelligence** | Advisor sentiment | Paid subscription |
| **EPFR** | Global fund flows | Institutional; paid |
| **Goldman VIP positioning** | Hedge fund positioning | Proprietary; not available |
| **Dealer gamma exposure** | GEX models | Requires options data (paid) |

### T3 — Advanced

| Source | Data | Notes |
|--------|------|-------|
| **Social media sentiment** (Twitter/X, Reddit) | Narrative tracking | Noisy; NLP pipeline needed |
| **Google Trends** | Search interest in financial terms | Free API; crude proxy |
| **News sentiment** (Bloomberg, RavenPack) | NLP-derived sentiment | Expensive; Phase 5+ |

### Challenge
Sentiment data is the **least standardized** layer. Sources vary in methodology, sample, and timing. Document provenance carefully; do not merge incompatible sentiment scales without normalization.

---

## Layer 4: Companies

### T0 — Required

| Source | Data | Frequency | Cost | Notes |
|--------|------|-----------|------|-------|
| **FRED** | Corporate profits (after tax, with IVA and CCAdj) | Quarterly | Free | Aggregate earnings proxy; **no price-derived yield at T0** |
| **FRED** | Nonfinancial corporate business debt | Quarterly | Free | Corporate leverage |

### T1 — Phase 3–4

| Source | Data | Frequency | Cost | Notes |
|--------|------|-----------|------|-------|
| **Financial Modeling Prep (FMP)** | Earnings calendar, EPS estimates, income statements | Quarterly | Free tier (250 calls/day) | Individual company data |
| **FRED** | Nonfinancial corporate business debt | Quarterly | Free | Corporate leverage |
| **FRED** | Default rates (Moody's) | Monthly | Free | Credit stress |

### T2 — Enhancement

| Source | Data | Notes |
|--------|------|-------|
| **FMP** (paid tier) | Earnings revisions, guidance | Revision breadth |
| **SEC EDGAR** | 10-K, 10-Q filings | Free; requires parsing pipeline |
| **Compustat** (via WRDS) | Fundamental database | Academic; comprehensive |
| **FactSet / Bloomberg** | Earnings estimates, revisions | Institutional; expensive |

### T3 — Advanced

| Source | Data | Notes |
|--------|------|-------|
| **Earnings call transcripts** | NLP analysis | Phase 5+ |
| **Supply chain data** | Company interdependencies | Phase 5+ |
| **Insider transaction data** | Form 4 filings | SEC EDGAR; parseable |

---

## Layer 5: Quantitative Relationships

### T0 — Phase 2 (Stub Only)

**No external data at T0.** L5 exists as schema + placeholder state in Phase 2. Do not ingest price, factor, or correlation data for L5 until L1–L4 and L6 produce real layer states.

```
Layer5PlaceholderState (Phase 2):
  status: enum [awaiting_upstream_layers]
  message: "L5 requires layer states from L1–L4, L6; no quant intelligence fabricated"
  confidence: 0.0
```

### T1 — Phase 3+ (After Upstream Layers Active)

| Source | Data | Frequency | Cost | Notes |
|--------|------|-----------|------|-------|
| **Layer states** | L1–L4, L6 state vectors | Daily | Internal | **Primary L5 input** — cross-layer statistical structure |
| **Kenneth French Data Library** | Factor returns | Daily | Free | Supplementary; for validating L5 state vs published factors |

### T2 — Enhancement

| Source | Data | Notes |
|--------|------|-------|
| **CBOE** | VIX term structure, SKEW | Vol surface context for L5 state transitions |
| **Computed from layer states** | Rolling cross-layer correlations | Derived, not raw price ingestion |

---

## Layer 6: Technical Price Behavior

### T0 — Required (Only Layer Permitted Raw Price at T0)

| Source | Data | Frequency | Cost | Notes |
|--------|------|-----------|------|-------|
| **Yahoo Finance** | SPX (^GSPC) OHLCV | Daily | Free | **Sole T0 price series** |
| **Yahoo Finance** | Sector ETFs (XLF, XLK, XLE, etc.) | Daily | Free | Sector rotation |
| **FRED** | Advance-decline line (if available) or compute from components | Daily | Free | Breadth |

### T1 — Phase 3–4

| Source | Data | Frequency | Cost | Notes |
|--------|------|-----------|------|-------|
| **Yahoo Finance** | Multi-asset OHLCV (TLT, GLD, USO, UUP, HYG, LQD) | Daily | Free | Intermarket; **L6 only** |
| **Yahoo Finance** | Index components for breadth calculation | Daily | Free | New highs/lows |
| **FRED** | McClellan oscillator inputs | Daily | Free | Breadth momentum |

### T2 — Enhancement

| Source | Data | Notes |
|--------|------|-------|
| **Polygon.io** | Intraday data | Intraday technical analysis |
| **TradingView** (manual export) | Chart data | Manual only; no automation per project rules |

---

## Cross-Layer / Infrastructure Sources

| Source | Purpose | Cost | Notes |
|--------|---------|------|-------|
| **FRED** | Macro event calendar (release dates) | Free | Avoid look-ahead bias |
| **Trading Economics** | Economic calendar | Free (limited) / Paid | Event scheduling |
| **NBER** | Recession dating | Free | Ground truth for L2 validation |
| **Shiller CAPE** (Yale) | Long-term valuation | Free | L4/L5 context |

---

## Recommended API Stack (Phase 2)

| Priority | API | Layers Served | Key |
|----------|-----|---------------|-----|
| 1 | FRED | L1, L2, L4 | Free registration |
| 2 | Yahoo Finance (`yfinance`) | **L6 only** | No key required |
| 3 | CFTC COT | L3 | No key (CSV download) |
| 4 | AAII | L3 | Scraping; check ToS |
| 5 | FMP | L4 (T1) | Free tier API key |
| 6 | Kenneth French | L5 (T1, after stub) | No key (direct download) |

**L5 Phase 2:** No external API — placeholder state only.

**Total licensable data cost for Phase 2–4: $0** (engineering, compliance, and scraping infrastructure are non-zero).

---

## Data Ingestion Architecture Notes

### Frequency Scheduling

| Schedule | Sources |
|----------|---------|
| Daily (after US close) | Yahoo Finance, VIX, credit spreads, rates |
| Weekly (Monday) | COT, AAII, fund flows, NFCI |
| Monthly (on release) | Employment, CPI, PMI, margin debt |
| Quarterly (on release) | GDP, earnings, SLOOS, corporate profits |

### Revision Policy

```
For each observation:
  store: value, release_date, revision_number, superseded_by (nullable)
  
On revision:
  1. Insert new observation with revision_number + 1
  2. Mark previous as superseded
  3. Do NOT delete previous (audit trail)
  4. Trigger layer state re-estimation if material
```

### Staleness Thresholds

| Layer | Max Staleness Before Warning | Max Before State Invalid |
|-------|------------------------------|--------------------------|
| L1 | 3 days | 7 days |
| L2 | 45 days | 90 days |
| L3 | 7 days | 14 days |
| L4 | 100 days | 120 days |
| L5 | 3 days | 7 days |
| L6 | 1 day | 3 days |

### Look-Ahead Bias Prevention

- Store `release_date` separately from `observation_date`
- Layer state estimators use `release_date <= as_of` filter only
- Backtesting must use point-in-time data (no revisions that weren't available at forecast time)

---

## Licensing & Compliance

| Source | Storage | Redistribution | Commercial Use |
|--------|---------|----------------|----------------|
| FRED | ✅ Allowed | ✅ With attribution | ✅ Allowed |
| Yahoo Finance | ⚠️ Personal use implied | ❌ Not permitted | ⚠️ Gray area; use for research only |
| FMP (free) | ✅ Limited | ❌ | ⚠️ Check terms |
| Kenneth French | ✅ Allowed | ✅ With attribution | ✅ Academic |
| CFTC | ✅ Public domain | ✅ | ✅ |

**Recommendation:** Store only derived/computed values from restricted sources if licensing is unclear. Keep raw data provenance pointing to source without redistributing raw data.

---

## Data Gaps & Mitigation

| Gap | Impact | Mitigation |
|-----|--------|------------|
| No real-time positioning for equities | L3 incomplete | CFTC futures proxy; accept limitation |
| Earnings data lag (45+ days) | L4 staleness | FRED aggregate profits; nowcast later |
| No geopolitical event feed | Exogenous shocks missed | Manual event tagging (Phase 4+) |
| No options flow data | L3/L5 gap | Defer to Phase 5; use VIX as proxy |
| International data sparse | US-centric model | OECD/BIS for global; per-region later |
| Alternative data absent | Narrative layer weak | Accept in V1; NLP pipeline in Phase 5 |

---

## Phase 2 Connector Priority

Build in this order:

1. `fred_connector` — serves L1, L2, L4
2. `cot_connector` + `aaii_connector` — serves L3 (non-price sentiment/positioning)
3. `yahoo_connector` — serves **L6 only**
4. `l5_stub` — writes placeholder L5 state; no external fetch
5. `fmp_connector` — serves L4 (T1 enhancement)
6. `french_connector` — serves L5 validation (Phase 3+, after stub retired)

Each connector implements a common interface:

```
DataConnector:
  - source_id: string
  - layer_ids: int[]
  - fetch(observation_date) → RawObservation[]
  - fetch_range(start, end) → RawObservation[]
  - health_check() → bool
```
