# Layer Definitions — UMSM V1

**Purpose:** Define scope, inputs, state representation, outputs, and failure modes for each of the six model layers.

Each layer is a **subsystem observatory**, not a trading signal generator.

---

## Layer Design Principles (All Layers)

1. **State before forecast** — Estimate current subsystem state before projecting forward
2. **Confidence is mandatory** — Every state and forecast carries a confidence score with explicit basis
3. **Provenance is mandatory** — Every value traces to source observations
4. **Staleness is explicit** — State includes `as_of` timestamp and `staleness_hours`
5. **Regime context is attached** — State is interpreted relative to current regime classification
6. **Dissent is preserved** — Internal disagreement within a layer (e.g., mixed macro indicators) is not averaged away

---

## Layer 1: Money & Credit

### Discipline Origin
Central banking, monetary economics, credit cycle theory (e.g., Dalio, Minsky, BIS frameworks).

### Subsystem Scope
The flow, cost, and availability of money and credit through the financial system. Includes central bank policy, banking system health, private credit conditions, and liquidity provision.

### What This Layer Models
- Policy stance (rates, balance sheet, forward guidance)
- Credit creation and destruction cycle phase
- Liquidity conditions (funding markets, repo, FX swap lines)
- Debt cycle positioning (short/medium/long-term debt cycles)
- Financial conditions index composite

### Primary Inputs

| Input | Frequency | Examples |
|-------|-----------|----------|
| Policy rates | Per meeting + daily | Fed Funds, ECB MRO, BOJ YCC |
| Central bank balance sheet | Weekly | Fed H.4.1, ECB assets |
| Yield curve | Daily | 2Y, 10Y, 30Y; curve shape metrics |
| Credit spreads | Daily | IG, HY, EM spreads |
| Lending standards | Quarterly | Fed SLOOS |
| Money supply | Weekly/monthly | M2, M3 proxies |
| Bank reserves / liquidity | Weekly | Reserve balances, RRP usage |
| Financial conditions indices | Daily/weekly | NFCI, GS FCI |

### State Vector (Conceptual)

```
Layer1State:
  policy_stance: enum [accommodative, neutral, restrictive, emergency]
  policy_direction: enum [easing, stable, tightening, pivoting]
  credit_cycle_phase: enum [early_expansion, mid_expansion, late_cycle, contraction, trough]
  liquidity_conditions: float [-1 (tight) to +1 (abundant)]
  financial_conditions: float [-1 (tight) to +1 (loose)]
  yield_curve_shape: enum [steep, normal, flat, inverted]
  debt_growth_rate: float (annualized)
  systemic_risk_score: float [0, 1]
  confidence: float [0, 1]
  as_of: datetime
  staleness_hours: float
```

### Layer Forecast (Phase 3+)

- Policy path probability distribution (next 3–6 meetings)
- Credit spread direction and magnitude
- Liquidity trajectory over 1M/3M/6M horizons

### Downstream Influence (Hypothesized)
→ Layer 2 (macro conditions follow financial conditions with lag)  
→ Layer 3 (liquidity drives risk appetite)  
→ Layer 4 (credit availability affects corporate financing)  
→ Layer 6 (liquidity flows into price)

### Failure Modes

| Failure | Description | Detection |
|---------|-------------|-----------|
| Policy lag misestimation | Markets price policy before official action | Compare layer state to market-implied policy |
| Credit-L1 decoupling | Spreads tighten despite tightening (e.g., 2017–2019) | Monitor spread vs policy divergence |
| Shadow banking blind spot | Non-bank credit growth invisible in traditional data | Track private credit AUM, CLO issuance |
| FX-denominated debt | Dollar credit cycle affects non-US differently | Per-currency regime splits (Phase 4+) |

### Challenge to Hierarchy
Layer 1 may not always lead. In crises, Layer 6 (price collapse) forces Layer 1 (emergency policy). Feedback edge L6→L1 is required.

---

## Layer 2: Macroeconomics

### Discipline Origin
Classical and modern macroeconomics: GDP, employment, inflation, trade, fiscal policy.

### Subsystem Scope
The real economy's production, employment, price level, and external balance. How aggregate economic activity evolves.

### What This Layer Models
- Growth trajectory (expansion, peak, contraction, trough)
- Inflation regime (disinflation, target, overheating, deflation)
- Labor market tightness
- Output gap estimate
- Fiscal policy impulse
- External sector balance

### Primary Inputs

| Input | Frequency | Examples |
|-------|-----------|----------|
| GDP / GDI | Quarterly | Real GDP, revisions |
| Employment | Monthly | NFP, unemployment rate, JOLTS |
| Inflation | Monthly | CPI, PCE, core measures |
| PMI / ISM | Monthly | Manufacturing, services |
| Retail sales / consumption | Monthly | Personal consumption expenditures |
| Industrial production | Monthly | IP index |
| Trade balance | Monthly | Exports, imports |
| Fiscal data | Varies | Deficit, spending bills |
| Leading indicators | Monthly | LEI, OECD CLI |

### State Vector (Conceptual)

```
Layer2State:
  growth_phase: enum [expansion, slowdown, contraction, recovery]
  growth_rate: float (annualized, real)
  growth_acceleration: float (2nd derivative)
  inflation_regime: enum [deflation, disinflation, target, overheating]
  inflation_rate: float
  inflation_direction: enum [falling, stable, rising]
  output_gap: float (percent of potential)
  labor_market_tightness: float [-1 (slack) to +1 (tight)]
  fiscal_impulse: float [-1 (contractionary) to +1 (expansionary)]
  recession_probability: float [0, 1]
  confidence: float [0, 1]
  as_of: datetime
  staleness_hours: float
```

### Layer Forecast (Phase 3+)
- GDP growth range over next 1–2 quarters
- Inflation trajectory
- Recession probability at 6M/12M horizons

### Downstream Influence (Hypothesized)
→ Layer 3 (macro drives sentiment)  
→ Layer 4 (growth drives earnings)  
→ Layer 5 (macro regime defines correlation structure)

### Failure Modes

| Failure | Description | Detection |
|---------|-------------|-----------|
| Revision risk | Initial prints routinely revised | Store initial vs revised; track revision magnitude |
| Soft data vs hard data divergence | PMIs signal expansion while GDP contracts | Track soft-hard spread as sub-metric |
| Global vs domestic | US macro diverges from global cycle | Multi-region state (Phase 4+) |
| Productivity shocks | AI/productivity breaks Phillips curve | Monitor unit labor costs vs wage growth |

### Challenge to Hierarchy
Layer 2 and Layer 1 are deeply entangled (financial conditions ↔ growth). Treating L1 as strictly upstream of L2 may be wrong in credit-driven expansions where L1 leads, but in supply shocks L2 (inflation) may force L1 (policy response).

---

## Layer 3: Psychology

### Discipline Origin
Behavioral economics, market psychology, sentiment analysis, positioning.

### Subsystem Scope
The collective beliefs, emotions, risk preferences, and positioning of market participants. The "mood" of the system.

### What This Layer Models
- Risk appetite (risk-on vs risk-off)
- Sentiment extremes (euphoria, despair, complacency)
- Positioning (crowded trades, deleveraging)
- Narrative dominance (what story drives behavior)
- Fear/greed cycle phase

### Primary Inputs

| Input | Frequency | Examples |
|-------|-----------|----------|
| Volatility indices | Daily | VIX, MOVE, VVIX |
| Sentiment surveys | Weekly/monthly | AAII, Investors Intelligence |
| Fund flows | Weekly | Equity, bond, MMF flows |
| Positioning data | Weekly | CFTC COT, dealer gamma |
| Put/call ratios | Daily | Equity PCR, index PCR |
| Margin debt | Monthly | FINRA margin |
| Insider activity | Weekly | Insider buy/sell ratios |
| Search/trend data | Daily | Google Trends (proxy) |
| Fear/greed indices | Daily | CNN FGI, proprietary |

### State Vector (Conceptual)

```
Layer3State:
  risk_appetite: float [-1 (risk-off) to +1 (risk-on)]
  sentiment_level: float [-1 (extreme fear) to +1 (extreme greed)]
  positioning_crowding: float [0 (uncrowded) to 1 (extremely crowded)]
  narrative: enum [growth, inflation, recession, policy, geopolitical, none_dominant]
  fear_greed_phase: enum [fear, recovery, greed, complacency]
  deleveraging_active: bool
  contrarian_signal: float [-1 to +1] (extreme = contrarian opportunity)
  confidence: float [0, 1]
  as_of: datetime
  staleness_hours: float
```

### Layer Forecast (Phase 3+)
- Sentiment mean-reversion probability
- Positioning unwind risk
- Volatility regime shift probability

### Downstream Influence (Hypothesized)
→ Layer 4 (sentiment affects valuations independent of fundamentals)  
→ Layer 6 (sentiment drives short-term price action)  
← Layer 6 (price moves reshape sentiment — feedback)

### Failure Modes

| Failure | Description | Detection |
|---------|-------------|-----------|
| Sentiment as coincident, not leading | Surveys lag price | Granger tests; lead-lag analysis |
| Structural shift in participants | Retail share changes sentiment dynamics | Track participant composition |
| Narrative misidentification | Wrong dominant story | Human review + NLP confidence |
| Positioning data gaps | CFTC covers futures only | Acknowledge coverage limits |

### Challenge to Hierarchy
Layer 3 may be the **fastest** layer, not the middle. In dislocations, L3 and L6 dominate while L1–L2 lag. The hierarchy may need time-scale decomposition, not just level ordering.

---

## Layer 4: Companies

### Discipline Origin
Fundamental analysis, equity research, credit analysis.

### Subsystem Scope
The financial health, competitive position, and earnings power of corporations — in aggregate (index level) and, eventually, at sector/granular level.

### What This Layer Models
- Earnings cycle phase
- Revenue growth trajectory
- Margin trends (expansion/compression)
- Balance sheet health (leverage, coverage)
- Capex and investment cycle
- Sector rotation dynamics

### Primary Inputs

| Input | Frequency | Examples |
|-------|-----------|----------|
| Earnings reports | Quarterly | EPS, revenue, guidance |
| Earnings estimates | Daily (revisions) | Consensus EPS, revision breadth |
| Profit margins | Quarterly | Net margin, operating margin |
| Balance sheet data | Quarterly | Debt/equity, interest coverage |
| Capex data | Quarterly | Capital expenditures |
| Buyback/dividend data | Quarterly | Shareholder returns |
| Sector earnings breadth | Quarterly | % beating estimates |
| Default rates | Monthly | HY default, bankruptcy filings |
| IPO/IPO pipeline | Monthly | New issuance |

### State Vector (Conceptual)

```
Layer4State:
  earnings_cycle_phase: enum [recovery, expansion, peak, contraction]
  earnings_growth_rate: float (year-over-year)
  earnings_revision_trend: enum [upgrading, stable, downgrading]
  margin_trend: enum [expanding, stable, compressing]
  balance_sheet_health: float [0 (distressed) to 1 (fortress)]
  capex_cycle: enum [trough, accelerating, peak, decelerating]
  sector_leadership: string[] (leading sectors)
  credit_stress_in_corp: float [0, 1]
  confidence: float [0, 1]
  as_of: datetime
  staleness_hours: float
```

### Layer Forecast (Phase 3+)
- Earnings growth trajectory next 2–4 quarters
- Margin direction
- Default probability for credit-sensitive indices

### Downstream Influence (Hypothesized)
→ Layer 5 (fundamentals define fair value anchors for quant models)  
→ Layer 6 (earnings surprises drive price)  
← Layer 2 (macro drives earnings)  
← Layer 1 (credit conditions affect corporate financing costs)

### Failure Modes

| Failure | Description | Detection |
|---------|-------------|-----------|
| Earnings quality | Accounting vs cash flow divergence | Track accruals ratio |
| Index composition bias | Magnificent 7 dominate index earnings | Equal-weight vs cap-weight state |
| Reporting lag | Quarterly data is 45+ days stale at entry | Staleness flag; nowcast models (Phase 4+) |
| Guidance game | Companies manage expectations | Track surprise frequency distribution |

---

## Layer 5: Quantitative Relationships

### Discipline Origin
Quantitative finance, statistical arbitrage, factor investing, econometrics.

### Subsystem Scope
**Cross-layer statistical structure** — relationships among subsystem states (L1–L4, L6), not raw price series. L5 studies how layer states co-move, diverge, and transition relative to one another.

### Phase 2 Status: Stub Only

L5 is **not active** in Phase 2. The platform persists a placeholder state:

```
Layer5PlaceholderState:
  status: awaiting_upstream_layers
  confidence: 0.0
  as_of: datetime
```

No factor returns, correlation matrices, or price-derived inputs are ingested for L5 until L1–L4 and L6 produce validated layer states. **Do not fabricate quant intelligence.**

### Primary Inputs (Phase 3+)

| Input | Source | Frequency |
|-------|--------|-----------|
| Layer 1 state vector | `layer_states` | Daily |
| Layer 2 state vector | `layer_states` | Daily |
| Layer 3 state vector | `layer_states` | Daily |
| Layer 4 state vector | `layer_states` | Daily |
| Layer 6 state vector | `layer_states` | Daily |
| Published factor returns (validation only) | Kenneth French | Daily |

### What This Layer Models (Phase 3+)
- Cross-layer state correlation regime (aligned, divergent, breakdown)
- Which layer pairs lead/lag in state transitions
- Coherence of subsystem states (system integration score)
- Statistical anomaly: one layer diverges from all others
- Persistence of cross-layer relationships over rolling windows

### State Vector (Conceptual — Phase 3+)

```
Layer5State:
  cross_layer_coherence: float [0 (fragmented) to 1 (aligned)]
  correlation_regime: enum [normal, elevated, breakdown]
  leading_layers: string[] (layers whose state transitions lead others)
  lagging_layers: string[] (layers that follow)
  dominant_state_pairs: string[] (e.g., "L1-L2", "L3-L6")
  integration_anomaly: bool (one layer diverges from system)
  system_tension_score: float [0, 1] (cross-layer disagreement magnitude)
  confidence: float [0, 1]
  as_of: datetime
  staleness_hours: float
```

### Layer Forecast (Phase 3+)
- Predicted cross-layer state transition (which layer changes phase next)
- Coherence trajectory (converging vs diverging subsystems)
- Persistence probability of current cross-layer structure

### Downstream Influence (Hypothesized)
→ Forecast Composer (system integration context)
← L1, L2, L3, L4, L6 layer states (sole inputs)

### Failure Modes

| Failure | Description | Detection |
|---------|-------------|-----------|
| Circular input | L5 reads L6 which encodes same info as L3 | Redundancy matrix on state vectors |
| Price leakage | Raw prices ingested into L5 | `series_layer_map` audit; L6-only price rule |
| Overfitting structure | Spurious cross-layer correlations in-sample | Out-of-sample transition hit rate |
| Stub overstay | L5 remains placeholder past Phase 3 gate | Phase gate: L1–L4 + L6 states validated first |

### Challenge to Hierarchy
Layer 5 is a **meta-layer** — it integrates other layers' states. It has no independent observatory. It must not become a hidden price-forecasting layer via L6 state passthrough.

---

## Layer 6: Technical Price Behavior

### Discipline Origin
Technical analysis, market microstructure, price action theory.

### Subsystem Scope
The observable price formation process: trends, patterns, support/resistance, volume dynamics, market structure. Price behavior as a **symptom** of the system, not the system itself.

### What This Layer Models
- Trend state (direction, strength, maturity)
- Market structure (higher highs/lows, range, breakout)
- Volume profile and participation
- Key price levels and zones
- Short-term momentum and exhaustion signals
- Intermarket technical relationships

### Primary Inputs

| Input | Frequency | Examples |
|-------|-----------|----------|
| OHLCV | Daily+ (intraday later) | Open, high, low, close, volume |
| Index/breadth | Daily | Advance-decline, new highs/lows |
| Intermarket prices | Daily | Bonds, dollar, commodities, sectors |
| Volume indicators | Daily | OBV, volume profile, VWAP |
| Volatility (realized) | Daily | Historical vol, ATR |
| Market internals | Daily | % above 200MA, McClellan oscillator |

### State Vector (Conceptual)

```
Layer6State:
  trend_direction: enum [strong_up, up, neutral, down, strong_down]
  trend_maturity: enum [early, mid, late, exhausted]
  market_structure: enum [uptrend, downtrend, range, breakout, breakdown]
  momentum: float [-1 to +1]
  breadth: float [-1 (weak) to +1 (strong)]
  key_levels: PriceLevel[] (support/resistance)
  volume_character: enum [accumulation, distribution, neutral, climactic]
  intermarket_confirmation: float [-1 (divergent) to +1 (confirming)]
  confidence: float [0, 1]
  as_of: datetime
  staleness_hours: float
```

### Layer Forecast (Phase 3+)
- Price direction probability over 1W/1M
- Key level breach probability
- Trend continuation vs reversal probability

### Downstream Influence (Hypothesized)
→ Market Forecast (price is the final observable output)  
→ Layer 3 (price drives sentiment — feedback)  
→ Layer 1 (policy responds to market conditions — feedback)

### Failure Modes

| Failure | Description | Detection |
|---------|-------------|-----------|
| Self-fulfilling patterns | Widely known levels become traps | Track level breach success rate |
| Regime-dependent efficacy | TA works in trends, fails in ranges | Score TA accuracy by regime |
| Timeframe conflict | Daily bullish, weekly bearish | Multi-timeframe state with explicit conflict |
| Price as sole focus | Overweighting L6 recreates what we're avoiding | Enforce L6 weight cap in composite |

### Critical Note
Layer 6 is the **most dangerous layer to overweight** because price is immediately observable and psychologically salient. The architecture must structurally prevent L6 from dominating the composite forecast without cross-layer confirmation.

---

## Cross-Layer Interaction Matrix (Hypothesized)

Rows = source, Columns = target. Values = expected interaction strength in normal conditions.

| Source → Target | L1 | L2 | L3 | L4 | L5 | L6 |
|-----------------|----|----|----|----|----|----|
| **L1** Money & Credit | — | Strong | Moderate | Moderate | Weak | Moderate |
| **L2** Macro | Moderate | — | Strong | Strong | Moderate | Weak |
| **L3** Psychology | Weak | Weak | — | Moderate | Weak | Strong |
| **L4** Companies | Weak | Moderate | Moderate | — | Strong | Moderate |
| **L5** Quant | Weak | Weak | Weak | Weak | — | Moderate |
| **L6** Technical | Moderate | Weak | Strong | Weak | Moderate | — |

**Feedback edges (dashed in architecture):** L6→L3, L6→L1, L3→L6, L2→L1

This matrix is a **seed hypothesis** for the interaction graph. All values are subject to recursive learning.

---

## Layer Independence vs Integration

| Mode | When | How |
|------|------|-----|
| **Independent** | State estimation (L1–L4, L6) | Each layer estimates state from its own observations only |
| **Stub** | L5 in Phase 2 | Placeholder state only; no external data |
| **Integrated** | L5 in Phase 3+ | L5 reads layer states from L1–L4, L6 |
| **Informed** | Forecast generation | Layers receive upstream states as read-only context |
| **Composed** | System snapshot | All layer states + graph materialized daily |
| **Learning** | Post-mortem | System loop scores state transitions; output loop scores forecasts |

Layers must **never** directly write to another layer's state. Communication is read-only via the interaction graph and forecast composer.
