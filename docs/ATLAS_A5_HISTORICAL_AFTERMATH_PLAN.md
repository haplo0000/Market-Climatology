# Atlas A5 Plan — Historical Aftermath (30 Trading Days)

**Status:** Planning only — no implementation  
**Goal:** When Atlas finds historical analogs, show **what actually happened in the 30 trading days after each match** — as labeled **historical aftermath**, separate from similarity ranking and separate from any forward claim about the query date  
**Mission:** Historical context only (`docs/UMSM_MISSION_LOCK.md`)  
**Prerequisites:** Atlas A0 (analogs), A1 (explain), A4 (narrative), `system_snapshots` corpus, `observations.spx_close` (read-only)

**Out of scope:** Forecasts, predictions, trading signals, alpha claims, outcome-conditioned analog ranking, weight optimization, layer rule changes, `mve/` modifications, skill scores, return-based k-NN, code (this document only).

**Deliverable after execution (not now):** `docs/ATLAS_A5_REPORT.md` + `umsm atlas aftermath` / `aftermath-date` (+ optional UI panel)

---

## Executive summary

Atlas today answers: *Which past days had a similar market-state description?* (A0–A1) and *How do we narrate that resemblance?* (A4).

Atlas A5 adds a **retrospective follow-on panel** per analog, plus an **aggregate pattern-frequency summary** across the top **N** analogs:

```
Analog date T (state match)  →  snapshots T+1 … T+30 (trading days)
                         ↓
              layer / L6 / regime deltas + factual SPX reference
                         ↓
              labeled "Historical aftermath" — not a forecast for today
                         ↓
              Analog Aftermath Pattern Frequency (across top N analogs)
                         ↓
              "Among historical analogs, the most repeated pattern was…"
              — never "this means today will…"
```

This is **what happened after that historical day**, not what **will** happen after the query date. Phase 4 (`docs/PHASE_4_MARKET_STATE_ATLAS_PLAN.md` §5.4) already sketched an optional collapsed descriptive follow-up; A5 formalizes it at **30 trading days**, per analog, with strict language and metric gates.

**Corpus baseline:** ~10,208 snapshot days (1986-01-02 → 2026-06-24), daily trading calendar aligned with `system_snapshots.snapshot_date`.

---

## Relationship to prior Atlas work

| Prior | A5 reuse |
|-------|----------|
| **A0** | Top-k analog dates (`find_nearest`); **must not** re-rank by aftermath |
| **A1** | `AnalogExplanation` per match; aftermath attaches **below** explain output |
| **A2/A3** | Unchanged; aftermath does not alter rarity or timeline |
| **A4** | New optional narrative block or appendix; fixed disclaimer extended |
| **Phase 4 §5.3–5.4** | Analog card forbids forward return on **similarity card**; A5 is a **separate, opt-in** panel |
| **Snapshots** | `layer_states`, `interaction_graph`, `dissent_map` at each trading day |
| **Observations** | `spx_close` for factual price reference only |
| **§8 Pattern frequency** | Aggregates per-analog aftermath over top N — never re-ranks analogs |

A5 **extends** analog browsing; it does not change fingerprinting, similarity weights, or layer estimation.

---

## 1. What aftermath data to show

### 1.1 Scope window (pre-registered)

| Parameter | Value | Notes |
|-----------|-------|-------|
| **Horizon** | **30 trading days** after analog date | Count from next snapshot row, not calendar days |
| **Anchor** | Analog `snapshot_date` = **T0** | Same date Atlas already surfaced as a match |
| **Window** | **T+1 … T+30** | Inclusive of up to 30 subsequent rows in `system_snapshots` |
| **Partial window** | If fewer than 30 rows remain before corpus end | Show `available_days` (e.g. 12/30) + `truncated: true` |

### 1.2 Per-analog aftermath bundle (minimum v1)

Each top analog (default **k = 3**, aligned with A4 narrative) gets one `HistoricalAftermathReport`:

| Section | Content |
|---------|---------|
| **Header** | Analog date, similarity score (from A0/A1, unchanged), window dates `T+1` → `T+N` |
| **State at match** | Regime + L1–L6 phases + L5 phase/coherence + dissent pairs at **T0** |
| **State at window end** | Same fields at **T+N** (N = min(30, available)) |
| **Layer change summary** | Per-layer: phase at T0 → phase at T+N; `changed: bool`; count of phase **flips** within window |
| **L6 / price-structure path** | L6 phase at T0, at T+N; ordered list of L6 phase segments or flip dates in window |
| **Regime path** | Regime at T0 → T+N; count of regime changes in window |
| **Dissent path** | Dissent signature at T0 vs T+N; pairs added/removed in window |
| **SPX factual reference** | See §7 |
| **Integrity flags** | `truncated`, `macro_stale_at_T0`, `macro_stale_during_window` |

### 1.2b Aggregate pattern frequency (across top N analogs)

After per-analog reports are built, A5 computes **Analog Aftermath Pattern Frequency** (see §8): which aftermath **patterns** recurred most often and most consistently among the **same top-N analog set** used for similarity (default **N = 3**, configurable to match A0/A4 k). This is a **descriptive histogram** over the analog sample — not a forecast for the query date.

### 1.3 Corpus cell base rates (optional v1.1, distinct from analog pattern frequency)

Descriptive **cell-level** stats across all corpus members sharing the query’s composite cell (not across analogs only):

> "Across **N** historical occurrences of this cell, L6 phase changed within 30 trading days on **X%** of cases (historical base rate)."

This is **corpus statistics**, not a prediction for the query date. Label: **historical base rate — not a forecast**. Deferred to v1.1 if v1 scope is tight.

### 1.4 What aftermath is NOT

| Not shown | Why |
|-----------|-----|
| Implied outcome for **query date** | Forecast creep |
| "Expected" or "typical" forward path for today | Prediction language |
| Pattern frequency mapped to query date as **likelihood** | Prediction creep |
| Ranked analogs by subsequent return | Outcome-conditioned similarity (Phase 4 forbidden) |
| MVE forecasts or transition predictions | `mve/` out of scope |
| Causal claims ("because Lehman, SPX fell") | Episode names ≠ causation (A4 rule) |

---

## 2. How to avoid forecast language

### 2.1 Fixed labeling (required on every surface)

| Element | Required text |
|---------|----------------|
| **Section title** | `Historical aftermath (30 trading days after match)` |
| **Subtitle** | `Retrospective context only — not a forecast, prediction, or trading recommendation.` |
| **SPX sub-label** | `Historical SPX reference — what occurred after this past date.` |
| **Closing line** | Same as A4 footer +: `Past aftermath does not predict future results.` |
| **Pattern frequency title** | `Analog aftermath pattern frequency (historical analog sample)` |
| **Pattern frequency subtitle** | `Descriptive recurrence across past analogs only — not a forecast for the query date.` |

### 2.2 Allowed verb tense and framing

| Allowed | Forbidden |
|---------|-----------|
| "After **2008-09-15**, L6 read **downtrend** for …" | "Markets **will** …" |
| "SPX **was** +4.2% over the 30 trading days following …" | "SPX **should** …" |
| "L3 phase **changed** from fear to …" | "Investors **should** …" |
| "In this historical episode, …" | "Likely to repeat …" |
| "**Among the historical analogs**, the most repeated aftermath pattern was …" | "**This means today will** …" |
| "Historical base rate: X% of cell members …" | "Implied target …" |
| "Query date **today** — aftermath below applies to **analog dates only**" | "If history repeats …" |
| "N of M analogs showed L6 **stayed uptrend**" | "A **bullish** setup …" |

### 2.3 Narrative lint rules (pre-registered)

Extend A4 forbidden patterns:

| Pattern | Action |
|---------|--------|
| `\bwill\b`, `\bexpect\b`, `\bexpected\b`, `\blikely\b` | Fail lint |
| `\bshould\b`, `\bsignal\b`, `\bsetup\b`, `\bedge\b` | Fail lint |
| `\bbullish\b`, `\bbearish\b` | Fail lint |
| `\boutperform\b`, `\balpha\b`, `\bbeat\b` | Fail lint |
| `\bbuy\b`, `\bsell\b`, `\bgo long\b`, `\bgo short\b` | Fail lint |
| `rally after`, `selloff ahead`, `implied return` | Fail lint |
| `if history repeats`, `similar setup means`, `this means today` | Fail lint |
| Green/red SPX without "historical" in same sentence | Warn in review |

### 2.4 Visual / UX rules (UI + CLI)

| Rule | Requirement |
|------|-------------|
| **Separation** | Aftermath never appears on the similarity score line |
| **Default collapsed** | CLI: `--aftermath` flag; UI: expand per analog |
| **Query vs analog** | Query date banner distinct from analog aftermath cards |
| **No color semantics** | SPX up/down shown in neutral typography; no "good/bad" |

---

## 3. Which metrics are allowed

All metrics are **descriptive**, computed **only from realized snapshot and observation history** after T0.

### 3.1 Layer and structure metrics (allowed)

| Metric | Definition | Source |
|--------|------------|--------|
| **Phase at T0 / T+N** | Discrete phase per layer | `layer_states` |
| **Phase flip count** | Number of times layer phase changed day-to-day in window | Snapshot sequence |
| **Layers changed** | Set of layers where phase(T0) ≠ phase(T+N) | Snapshot sequence |
| **L5 coherence delta** | `coherence(T+N) − coherence(T0)` numeric | L5 `state_data` |
| **L5 phase change** | e.g. fragmented → redundant | L5 phase field |
| **Regime change count** | Changes in `interaction_graph.regime_code` | Snapshots |
| **Dissent delta** | Pairs added/removed vs T0 | `dissent_map` |
| **Days in window** | N ≤ 30 | Row count |
| **Dominant L6 phase** | Mode of L6 phase in window (tie-break: last) | Snapshots |

### 3.2 SPX metrics (allowed, tightly labeled)

| Metric | Definition | Notes |
|--------|------------|-------|
| **SPX close at T0** | Last available `spx_close` with `release_date ≤ T0` | PIT-aligned |
| **SPX close at T+N** | Same rule at window end | |
| **Net % change** | `(close_T+N / close_T0 − 1) × 100` | Label **historical**; 2 decimal places |
| **Observed range %** | `(max_close − min_close) / close_T0` in window | "Observed range", not volatility forecast |
| **Max drawdown %** | Peak-to-trough decline from running max close in window | **Pattern-frequency / per-analog only**; label "historical max drawdown in window" |
| **Max run-up %** | Trough-to-peak gain from running min close in window | Same labeling rules as drawdown |
| **Missing price days** | Count of window days without SPX observation | Flag only |

### 3.3 Pattern-frequency metrics (allowed, across top N analogs)

Computed only after per-analog `HistoricalAftermathReport` objects exist. **Input set = top N analogs from A0 ranking (unchanged order)** — never re-sorted by outcome.

| Family | Buckets / outputs | Rule |
|--------|-------------------|------|
| **L6 path** | `stayed_uptrend`, `stayed_downtrend`, `stayed_range`, `shifted_to_range`, `shifted_to_downtrend`, `shifted_to_uptrend`, `mixed_path` | See §8.1 |
| **Layer change** | Per layer L1–L6: `changed` / `unchanged` (phase T0 vs T+N) | Count and % of analogs |
| **Dissent pattern** | `same_dissent_persisted`, `dissent_resolved`, `new_dissent_appeared`, `fragmentation_increased`, `fragmentation_decreased` | See §8.3 |
| **Coherence pattern** | `coherence_improved`, `coherence_worsened`, `coherence_stayed_similar` | Pre-registered thresholds §8.4 |
| **SPX distribution** | `positive`, `negative`, `flat`; median return; observed range; max drawdown; max run-up | Distribution over analog sample only |

**Consistency score (optional display):** fraction of analogs sharing the **mode** bucket per family (e.g. 2/3 = 67%). Descriptive only — not confidence in a forward outcome.

### 3.4 Corpus cell base-rate metrics (v1.1, allowed — distinct from §3.3)

| Metric | Definition |
|--------|------------|
| **Cell flip rate** | % of same-cell dates where layer X flipped within 30td |
| **Cell median SPX %** | Median historical 30td return for cell members |

Must be labeled **historical distribution among past cell members** — never mapped to query date as expectation.

---

## 4. Which metrics are prohibited

| Category | Prohibited examples | Why |
|----------|---------------------|-----|
| **Forecasting** | Expected return, implied path, confidence interval for query date | Mission lock |
| **Trading** | Signals, entries, stops, position size, R-multiple | Out of scope |
| **Alpha** | Sharpe, alpha, IR, beat benchmark, hit rate as product | No alpha claims |
| **Risk as advice** | "Max drawdown implies reduce exposure" | Trading creep |
| **Outcome ranking** | Sort analogs by 30td return or by pattern "success" | Phase 4 §2.1 |
| **Pattern → prediction** | "Most common pattern therefore applies today" | Mission lock |
| **Optimization** | Tune similarity weights to maximize return match | Forbidden |
| **MVE** | Model hit, persistence hit, transition probability | `mve/` unchanged |
| **Skill** | P3 skill scores, baseline comparison | Not A5 purpose |
| **Vol as signal** | "High vol ahead" from historical vol | Predictive framing |
| **Causal attribution** | "Caused by Fed" | Not in snapshot model |
| **Forward-filled fiction** | Impute missing future layers | Honesty |

**Sharpe, Sortino, CVaR, beta, correlation to factors:** prohibited in v1.

**Drawdown:** prohibited as a headline metric in v1 (too easily read as risk advice). If ever added in v1.2, only as "historical peak-to-trough in window" with double disclaimer — defer.

---

## 5. How to display next-30-day layer changes

### 5.1 Data resolution

```sql
-- Conceptual: next 30 trading-day snapshots after analog date
SELECT snapshot_date, layer_states, interaction_graph, dissent_map
FROM system_snapshots
WHERE snapshot_date > :analog_date
ORDER BY snapshot_date ASC
LIMIT 30
```

Use existing `fetch_snapshot` / fingerprint helpers — **read-only**, no new layer logic.

### 5.2 Display format (CLI + UI)

**Per analog — compact table:**

```
Historical aftermath (30 trading days after 2008-09-15)     [similarity 0.95]
Window: 2008-09-16 → 2008-10-27 (30/30 trading days)
Retrospective only — not a forecast.

Layer          At match (T0)    After 30td (T+30)   Flips in window
─────────────  ───────────────  ─────────────────   ───────────────
L1 Credit      late_cycle       late_cycle          0
L2 Macro       slowdown         contraction         1
L3 Psychology  fear             fear                0
L4 Business    deteriorating    deteriorating       0
L5 Coherence   redundant        fragmented          1
L6 Price       downtrend        downtrend           0
Regime         liquidity_contraction  liquidity_contraction  0
```

**Flip log (when flips > 0):**

```
Layer flips in window:
  L2 Macro: slowdown → contraction on 2008-10-03
  L5 Coherence: redundant → fragmented on 2008-10-15
```

### 5.3 Interpretation guardrails (inline copy)

| Condition | Required note |
|-----------|----------------|
| L2–L4 flip count = 0 but window spans month boundary | "Macro/sentiment layers may update on monthly release cadence; zero flips does not mean no macro news." |
| `macro_stale_at_T0` | Reuse A4 staleness sentence |
| Partial window | "Only N trading days available before corpus end." |

### 5.4 Layers with slow update cadence

L2, L3, L4 phases may be **unchanged for many consecutive trading days** because inputs are monthly forward-filled (`docs/STALENESS_POLICY.md`). A5 must **not** treat zero flips as "stability signal" — show flip count as **structural fact** only.

---

## 6. How to display next-30-day L6 / market structure changes

L6 is the **price-structure layer** (uptrend / downtrend / range per `umsm/layers/l6.py`). Aftermath focuses on **documented phase path**, not raw OHLC engineering.

### 6.1 Required L6 fields

| Field | Description |
|-------|-------------|
| `l6_phase_t0` | Phase at analog date |
| `l6_phase_t_end` | Phase at T+N |
| `l6_flip_count` | Day-to-day phase changes in window |
| `l6_segments` | Ordered runs: `{phase, start_date, end_date, days}` |

**Example prose (templated):**

> Historical L6 path after **2008-09-15**: **downtrend** throughout the 30-trading-day window (no phase change).

> Historical L6 path after **2020-03-16**: **downtrend** (18 days) → **range** (12 days).

### 6.2 Allowed L6 characterizations

| Pattern | Template |
|---------|----------|
| No change | "L6 remained **{phase}** for all {N} trading days after the match." |
| Single transition | "L6 shifted from **{a}** to **{b}** on **{date}**." |
| Multiple transitions | "L6 changed phase **{k}** times; dominant phase: **{mode}**." |

### 6.3 Forbidden L6 language

| Forbidden | Replacement |
|-----------|-------------|
| "Bullish structure ahead" | "L6 read uptrend in window" |
| "Trend reversal signal" | "L6 phase changed from X to Y on date" |
| "Support held" | Not in layer model — omit |
| "Breakout likely" | Omit |

### 6.4 Coherence with dissent

If L6 flips while L3 unchanged, show **fact** only:

> "L6 phase changed; L3 psychology phase unchanged in snapshot (monthly cadence may apply)."

Do not resolve the tension — preserve A4 dissent honesty.

---

## 7. How to display SPX movement without implying prediction

### 7.1 Purpose

SPX is included because operators expect a **familiar reference scale** for historical episodes. It is **context**, not the product, and **must not dominate** layer aftermath.

### 7.2 Display block (per analog)

```
Historical SPX reference (30 trading days after 2008-09-15)
  SPX at match (T0):     1,192.70
  SPX after 30td (T+30): 966.30
  Net change:            -19.0%   [historical fact — not a forecast]
  Observed range:        24.1% of T0 close (high/low in window)
```

### 7.3 Rules

| Rule | Requirement |
|------|-------------|
| **Always pair with disclaimer** | Subtitle + "not a forecast" on same panel |
| **No directional adjectives** | Avoid "crashed", "soared" — use numeric % |
| **No comparison to query date** | Do not show "implied move for today" |
| **No ranking** | Do not sort analogs by SPX return |
| **PIT prices** | `observations` with `release_date ≤ date` per staleness policy |
| **Secondary placement** | Below layer table; smaller visual weight in UI |
| **Missing data** | "SPX reference unavailable for this window" — no backfill |

### 7.4 When SPX is especially misleading

| Scenario | Warning |
|----------|---------|
| Analog in low-liquidity holiday week | Note thin trading if detected |
| Truncated window | "% change covers N days, not 30" |
| T0 during halt/gap era | Optional footnote: "Extreme single-day moves may dominate window %" |

**Sharpe, Sortino, CVaR, beta, correlation to factors:** prohibited in v1.

**Drawdown as headline trading metric:** prohibited. **Historical max drawdown in window** is allowed **only** inside per-analog aftermath and analog pattern-frequency SPX distribution (§3.2, §8.5), with fixed label and no risk-advice framing.

---

## 8. Analog Aftermath Pattern Frequency

**Purpose:** Across the **top N historical analogs** (same dates and order as A0/A4 similarity output), summarize which **aftermath patterns recurred most often and most consistently** over the next 30 trading days. This answers: *When past days looked like this, what **did** happen afterward — and how **uniform** was that small sample?*

**Critical distinction:** Pattern frequency describes **the analog sample**, not the **query date**. It must never be translated into a forward claim.

### 8.0 Scope and inputs

| Parameter | Value |
|-----------|-------|
| **N** | Default 3 (match A4); CLI `--analogs N` |
| **Analog order** | Fixed A0 similarity order — **never** re-ranked by aftermath |
| **Per-analog input** | `HistoricalAftermathReport` for each analog (§1.2) |
| **Minimum sample** | If fewer than N analogs have any forward window, use `available_analogs` and flag `incomplete_sample` |
| **Truncated analogs** | Include in frequency counts with `truncated: true`; SPX metrics use available days only |

### 8.1 L6 path — repeated most often

Classify each analog’s 30td (or partial) L6 behavior into **exactly one** primary bucket:

| Bucket | Classification rule |
|--------|---------------------|
| **stayed_uptrend** | `l6_phase_t0 == uptrend` AND `l6_phase_t_end == uptrend` AND `l6_flip_count == 0` |
| **stayed_downtrend** | `l6_phase_t0 == downtrend` AND `l6_phase_t_end == downtrend` AND `l6_flip_count == 0` |
| **stayed_range** | `l6_phase_t0 == range` AND `l6_phase_t_end == range` AND `l6_flip_count == 0` |
| **shifted_to_range** | `l6_phase_t_end == range` AND `l6_phase_t0 != range` |
| **shifted_to_downtrend** | `l6_phase_t_end == downtrend` AND `l6_phase_t0 != downtrend` |
| **shifted_to_uptrend** | `l6_phase_t_end == uptrend` AND `l6_phase_t0 != uptrend` |
| **mixed_path** | `l6_flip_count >= 2` OR path does not fit a single end-state bucket above |

**Display priority (v1 CLI):** report counts for all buckets; headline mode may collapse to the user-facing families **stayed uptrend**, **shifted to range**, **shifted to downtrend**, **mixed path** by mapping `stayed_downtrend` / `stayed_range` / `shifted_to_uptrend` in the secondary line (e.g. "including 2 that **stayed downtrend**").

**Tie for mode:** list all modes with equal count; prose: "tied between …".

**Output fields:**

```
l6_path_counts: { stayed_uptrend: int, shifted_to_range: int, ... }
l6_path_mode: str | list[str]
l6_path_consistency: float   # mode_count / N
```

**Example allowed prose:**

> Among the **3** historical analogs, the most repeated L6 aftermath pattern was **stayed downtrend** (2 of 3). One analog showed a **mixed path**.

**Forbidden:** "L6 is likely to stay in downtrend."

### 8.2 Layer changes — repeated most often

For each layer **L1–L6**, tabulate `changed` vs `unchanged` where:

```
changed  := phase(T0) != phase(T+N)
unchanged := phase(T0) == phase(T+N)
```

**Output per layer:**

```
layer_change_counts[Lx]: { changed: int, unchanged: int }
layer_change_mode[Lx]: "changed" | "unchanged"
layer_change_consistency[Lx]: float
```

**Display table (pattern frequency summary):**

```
Layer          Changed    Unchanged    Most repeated
─────────────  ─────────  ───────────  ─────────────
L1 Credit      0 / 3      3 / 3        unchanged
L2 Macro       2 / 3      1 / 3        changed
...
```

**Note:** Monthly layers may show `unchanged` frequently for **structural** reasons (staleness cadence) — reuse §5.4 caveat in summary footer.

**Forbidden:** "L2 will change."

### 8.3 Dissent pattern changes

Map each analog’s dissent signature at T0 vs T+N to **one primary** dissent aftermath class:

| Class | Rule |
|-------|------|
| **same_dissent_persisted** | `dissent(T0) == dissent(T+N)` and non-empty |
| **dissent_resolved** | `dissent(T0)` non-empty and `dissent(T+N)` empty |
| **new_dissent_appeared** | `dissent(T0)` empty and `dissent(T+N)` non-empty |
| **fragmentation_increased** | `\|dissent(T+N)\| > \|dissent(T0)\|` (pair count) |
| **fragmentation_decreased** | `\|dissent(T+N)\| < \|dissent(T0)\|` and both non-empty |

**Priority when multiple apply:** resolved/appeared > increased/decreased > persisted (document in implementation; pre-registered).

**Output:**

```
dissent_pattern_counts: { ... }
dissent_pattern_mode: str
dissent_pattern_consistency: float
```

**Forbidden:** "Dissent will resolve."

### 8.4 Coherence pattern

Using L5 `cross_layer_coherence` at T0 and T+N (skip analog if either missing):

| Class | Rule (pre-registered) |
|-------|----------------------|
| **coherence_improved** | `coherence(T+N) - coherence(T0) > +0.10` |
| **coherence_worsened** | `coherence(T+N) - coherence(T0) < -0.10` |
| **coherence_stayed_similar** | `\|delta\| <= 0.10` |

Threshold **0.10** fixed in spec — no tuning on outcomes.

**Output:**

```
coherence_pattern_counts: { improved, worsened, stayed_similar, missing }
coherence_pattern_mode: str
coherence_pattern_consistency: float
```

**Forbidden:** "Coherence should improve."

### 8.5 SPX historical movement distribution

Over the **same top N analogs**, compute a **distribution summary** (not a single path):

| Metric | Definition | Display |
|--------|------------|---------|
| **Direction bucket** | `positive` if net % > +1.0%; `negative` if < -1.0%; else `flat` | Counts: e.g. 2 positive, 1 negative |
| **Median return** | Median of per-analog net % changes | "Median historical 30td SPX change among analogs: **-X%**" |
| **Observed range** | Per analog: range %; report median and min–max across analogs | Historical sample dispersion |
| **Max drawdown** | Per analog: peak-to-trough % in window; report median and max | Label: "historical max drawdown in window" |
| **Max run-up** | Per analog: trough-to-peak % in window; report median and max | Label: "historical max run-up in window" |

**Flat threshold ±1.0%** pre-registered (avoids noise labeling).

**Example allowed prose:**

> Among the historical analogs, SPX was **negative** in 2 of 3 cases over the following 30 trading days. Median historical return: **-12.4%**. Median historical max drawdown in window: **-18.1%** (retrospective reference only).

**Forbidden:**

- "Expected return -12%"
- "Bearish analog sample"
- Ranking which analog had "best" or "worst" return (list dates in similarity order only)

### 8.6 Pattern frequency output format

**Section header (required):**

```
ANALOG AFTERMATH PATTERN FREQUENCY
Historical analog sample (N=3) — retrospective only, not a forecast.
```

**Summary sentence template (required lead):**

> **Among the historical analogs**, the most repeated aftermath pattern was **{primary_mode_description}** ({count} of {N}).

Where `{primary_mode_description}` may combine families, e.g.:

> … **L6 stayed downtrend** (2 of 3) **and L2 macro changed** (2 of 3).

**Never use:**

> This means today will …

**Secondary bullets:** one line per family (L6 path, layer modes, dissent, coherence, SPX distribution).

**Low-consistency warning (auto-inject when mode < 50%):**

> No single aftermath pattern dominated this analog sample ({best}% at most). Treat as heterogeneous historical context.

### 8.7 What pattern frequency is NOT

| Not allowed | Why |
|-------------|-----|
| Re-ranking analogs by SPX or by "best match to mode" | Outcome conditioning |
| Using pattern mode to adjust similarity weights | Optimization |
| Stating probability for query date | Forecast |
| "Signal", "setup", "edge", "bullish", "bearish" | Trading / prediction language |
| Expanding N until a pattern "wins" | Data dredging |

Pattern frequency is **descriptive statistics over N pre-selected analogs** — a compact historian's footnote, not a model output.

---

## 9. How to integrate into Atlas analogs and narrative

### 9.1 Module layout (spec only)

| Path | Role |
|------|------|
| `umsm/atlas/aftermath.py` | Window resolver, per-analog deltas, SPX reference, **pattern frequency aggregator**, formatters |
| `umsm/cli/atlas.py` | `aftermath`, `aftermath-date` handlers |
| `tests/test_atlas_a5.py` | Synthetic snapshot chains; pattern-frequency counts; lint tests |

**No changes** to `umsm/atlas/core.py` similarity, layer builders, or `mve/`.

### 9.2 CLI integration

```
python -m umsm atlas aftermath              # top-N analogs + per-analog aftermath + pattern frequency
python -m umsm atlas aftermath-date DATE
python -m umsm atlas explain-date DATE --aftermath   # A1 + aftermath appendix
```

| Flag | Purpose |
|------|---------|
| `--window 30` | Fixed default; document only in v1 |
| `--analogs 3` | Top N for aftermath + pattern frequency (match A4 top-k) |
| `--no-spx` | Layer-only aftermath; SPX distribution omitted from pattern summary |
| `--no-patterns` | Per-analog panels only; skip §8 aggregate (research mode) |
| `--json` | Machine-readable for UI |

### 9.3 A1 explain integration

After existing `AnalogExplanation` block per analog, append **collapsed** section:

```
--- Historical aftermath (retrospective) ---
[aftermath table + SPX reference + disclaimer]
```

After all analogs, append **pattern frequency summary** (§8.6):

```
--- Analog aftermath pattern frequency ---
Among the historical analogs, the most repeated aftermath pattern was ...
```

Similarity section **unchanged** above the fold.

### 9.4 A4 narrative integration

**Option A (recommended v1):** New block **E. Historical aftermath** after block D (Episode), only when `--aftermath` or `atlas narrative-date --aftermath`:

> **E. Historical aftermath (analog dates only)**  
> For analog **{date1}** ({similarity}): over the next 30 trading days, L6 remained **{phase}**; **{k}** layers changed phase; SPX **{±X}%** (historical reference).  
> … one sentence per top analog maximum …  
> **Pattern frequency:** Among the historical analogs, the most repeated L6 aftermath pattern was **{mode}** ({count} of {N}). …

**Option B (deferred):** Inline in block C — rejected for v1 because usage review flagged narrative **over-repetition**; keep aftermath opt-in.

**Forbidden in narrative:** aggregate SPX without "historical analog sample" qualifier; any sentence beginning with "This means today…"

### 9.5 Deployable UI integration (post-A5)

| Surface | Change |
|---------|--------|
| **Analog cards** (`ui/templates/partials/analogs.html`) | Expandable per-analog "Historical aftermath" |
| **Pattern frequency panel** | Summary card below analog list: §8.6 table + lead sentence |
| **Trust banner** | If aftermath visible: "Showing past outcomes for analog dates — not a forecast for today." |
| **JSON API** | `?aftermath=1` → `analog_aftermath[]` + `aftermath_pattern_frequency` object |

UI work is **Phase A5.7** after CLI proves wording.

### 9.6 Data flow

```
Query snapshot (T_query)
    → A0 find_nearest (unchanged ranking) → top N analog dates
    → A1 explain_analog (unchanged)
    → A5 build_aftermath(analog_date) for each of top-N
           → load snapshots (T+1…T+30)
           → load SPX observations (PIT)
           → emit HistoricalAftermathReport per analog
    → A5 aggregate_pattern_frequency(reports) → AnalogAftermathPatternFrequency
    → CLI / narrative / UI formatters
```

**Critical:** `build_aftermath` and `aggregate_pattern_frequency` use **analog dates only** — never the query date's forward window.

---

## 10. Risks

| Risk | Severity | Mitigation |
|------|----------|------------|
| **Users read aftermath as forecast for today** | Critical | Fixed labels, opt-in display, query/analog visual separation, usage review sign-off |
| **Pattern frequency read as "what happens next"** | Critical | Required lead sentence "Among the historical analogs…"; forbid "this means today"; low-consistency warning |
| **SPX dominates attention over layer state** | High | Layer table first; SPX distribution last in pattern summary; `--no-spx` mode |
| **Small N sample overgeneralization** | High | Show N explicitly; heterogeneity warning when mode < 50%; no "typical outcome" |
| **Single-path fallacy** | High | Per-analog detail + aggregate counts; no single-analog headline |
| **Outcome-conditioned ranking creep** | Critical | Code review: no import path from aftermath into `similarity_score` |
| **Mode picking after seeing data** | Medium | Pre-registered buckets and thresholds (§8); no post-hoc bucket merge |
| **Monthly layer staleness misread as calm** | Medium | Staleness notes on L2–L4; flip log shows dates |
| **Truncated windows near corpus end** | Medium | `truncated` flag; exclude or flag in SPX distribution |
| **Crisis week analog clustering** | Medium | 2008 analogs inflate mode counts — acceptable if labeled as sample composition |
| **Regulatory / compliance perception** | Medium | Mission-lock footer on every aftermath and pattern-frequency block |
| **Scope creep into MVE** | High | Explicit prohibition; no transition_episodes table reads in v1 |
| **Narrative bloat** | Medium | Opt-in block E; pattern frequency capped at one paragraph |

---

## 11. Recommended implementation path

### Phase A5.0 — Spec lock (this document)

- [ ] Reviewer sign-off on allowed/prohibited metrics and fixed labels  
- [ ] Usage review spot-check on 3 dates: 2008-09-15, 2020-03-16, 2026-06-24  

### Phase A5.1 — Window engine

- [ ] `resolve_forward_window(conn, analog_date, n=30) → list[snapshot_date]`  
- [ ] `truncated` and `available_days` metadata  
- [ ] Unit tests: full window, partial window, no window  

### Phase A5.2 — Layer / L6 delta builder

- [ ] `LayerAftermathDelta` per layer + regime + dissent  
- [ ] Flip log with dates  
- [ ] L6 segment list  
- [ ] Tests: synthetic 30-day phase paths  

### Phase A5.3 — SPX reference builder

- [ ] PIT `spx_close` at T0 and T+N  
- [ ] Net %, observed range, max drawdown, max run-up per analog  
- [ ] Missing-data handling  
- [ ] Tests: known price sequence  

### Phase A5.3b — Pattern frequency aggregator

- [ ] `aggregate_pattern_frequency(reports, n)` — §8.1–8.5 buckets  
- [ ] Mode, consistency, heterogeneity warning  
- [ ] Tests: 3-analog synthetic with tied and unanimous modes  
- [ ] Lint: forbidden words in formatted pattern summary  

### Phase A5.4 — CLI + formatters

- [ ] `atlas aftermath` / `aftermath-date`  
- [ ] `explain-date --aftermath`  
- [ ] Forbidden-language lint in tests (extend A4 patterns)  
- [ ] `docs/ATLAS_A5_REPORT.md` with E1/E5/E8 examples  

### Phase A5.5 — Narrative hook (opt-in)

- [ ] Block E composer: per-analog sentences + pattern-frequency paragraph (§8.6)  
- [ ] `--aftermath` flag on `narrative-date`  

### Phase A5.6 — UI per-analog panel (optional)

- [ ] Expand analog cards in Daily Market Brief  
- [ ] Trust banner when aftermath expanded  

### Phase A5.7 — UI pattern frequency panel (optional)

- [ ] `aftermath_pattern_frequency` summary card  
- [ ] JSON field behind `?aftermath=1`  

### Acceptance gates (A5 complete)

| Gate | Pass criterion |
|------|----------------|
| **G-A5-1** | Zero forward-looking / forbidden words in golden outputs |
| **G-A5-2** | Similarity ranking identical with/without aftermath flag |
| **G-A5-3** | Every output contains "historical aftermath" + "not a forecast" |
| **G-A5-4** | No `mve/` or layer rule diffs |
| **G-A5-5** | 2008-09-15: per-analog table + pattern frequency with "Among the historical analogs…" lead |
| **G-A5-6** | Truncated window handled for analogs within 30td of corpus end |
| **G-A5-7** | Pattern frequency never re-ranks analogs; N matches `--analogs` |

---

## Fixed disclaimer block (copy-paste for implementers)

```
HISTORICAL AFTERMATH — RETROSPECTIVE CONTEXT ONLY
What follows describes what occurred after past analog dates.
It is not a forecast, prediction, or trading recommendation.
Past outcomes do not predict future results.
Pattern frequency summarizes a small historical analog sample — not an expectation for today.
Market-state intelligence only — no alpha claims.
```

---

## References

- `docs/UMSM_MISSION_LOCK.md`
- `docs/PHASE_4_MARKET_STATE_ATLAS_PLAN.md` (§5.3–5.4)
- `docs/ATLAS_A4_NARRATIVE_PLAN.md` (forbidden forward language)
- `docs/USAGE_REVIEW_REPORT.md` (narrative-first, staleness caveats)
- `docs/STALENESS_POLICY.md`
- `docs/LAYER_DEFINITIONS.md` (L5/L6 scope)
- `config/series_catalog.yaml` (`spx_close`)

---

*Planning document only. No code, layer logic, or `mve/` changes until A5 implementation is explicitly approved.*
