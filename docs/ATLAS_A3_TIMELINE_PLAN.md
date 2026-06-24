# Atlas A3 Plan — State Timeline

**Status:** Planning only — no implementation  
**Goal:** Show the **historical distribution of a market state through time** — when it appeared, how it clustered, and how its frequency evolved  
**Mission:** Historical context only (`docs/UMSM_MISSION_LOCK.md`)  
**Prerequisites:** Atlas A0 (similarity), A1 (explain), A2 (frequency/rarity), episode library E1–E8

**Out of scope:** Forecasts, returns, drawdown panels, trading language, alpha claims, layer rule changes, `mve/` modifications, outcome-conditioned timelines, code (this document only).

**Deliverable after execution (not now):** `docs/ATLAS_A3_REPORT.md` + `umsm atlas timeline` / `timeline-date`

---

## Executive summary

Atlas A2 answers: *How rare is this state in the full corpus?*  
Atlas A3 answers: *How did this state move through history?*

A timeline view turns a point-in-time fingerprint into a **temporal footprint** — first sighting, peak periods, episode overlap, decade shifts, evolving rarity, and drought/burst structure. This is **descriptive chronology**, not prediction.

```
Query date  →  composite cell key  →  ordered occurrence dates
                                         ↓
              decade bars | episode windows | streaks | gaps | peak years
                                         ↓
              human reads historical context — no forward claim
```

**Corpus baseline:** ~10,208 snapshot days (1986-01-02 → 2026-06-24), daily trading calendar.

---

## Relationship to prior atlas work

| Prior | A3 reuse |
|-------|----------|
| **A0** | `AtlasFingerprint`, `composite_cell_key` |
| **A2** | `StateFrequencyIndex.dates_by_cell`, decade counts, first/most-recent |
| **A1** | Optional compact timeline summary in `explain-*` (post-A3) |
| **Episodes** | `umsm/snapshot/episodes.py` — E1–E8 anchors and `window_days` |
| **Phase 4 plan** | Composite cell = regime + phase tuple + L5 + dissent |

A3 **extends** A2; it does not replace `atlas rarity`. Rarity is corpus-static; timeline is corpus-dynamic.

---

## State key (pre-registered)

Default query key = **composite cell** (same as A2 primary):

```
(regime, L1–L4+L6 phase tuple, L5 phase, dissent signature)
```

Optional future flag (spec only, not required for A3 v1):

```
--dimension composite | phase | regime | dissent
```

**A3 v1:** composite cell only. Dimension-specific timelines deferred to A3.1 unless trivial reuse of `dates_by_*` maps from A2 index.

---

## Six planning questions

### 1. When did this state first appear?

**Definition:** Earliest `snapshot_date` in the corpus where the composite cell matches the query date's cell.

| Field | Source |
|-------|--------|
| `first_occurrence` | `min(dates_by_cell[cell])` |
| `years_since_first` | Query date − first occurrence (calendar years, 1 decimal) |
| `corpus_coverage` | % of corpus span after first occurrence |

**Presentation:**

```
First occurrence:  2008-08-21  (17.8y before query)
Corpus note:       State absent for first 22.6y of corpus (1986–2008)
```

**Caveat (staleness):** First appearance reflects **first daily snapshot match**, not necessarily first economic occurrence. Monthly macro phases can make a cell appear in bursts once L2/L3/L4 labels align.

**No claim:** "First time ever in markets" — only first in UMSM corpus.

---

### 2. When did it appear most frequently?

**Definition:** The calendar period with the **highest density** of matching days — not a single date.

**Pre-registered aggregation windows:**

| Window | Use |
|--------|-----|
| **Calendar year** | Primary peak identifier |
| **Calendar month** | Secondary (crisis clusters) |
| **Rolling 21 trading days** | Short burst detection |
| **Rolling 252 trading days** | Annual regime context |

**Metrics per window type:**

| Metric | Formula |
|--------|---------|
| `peak_year` | Year with max count of matching days |
| `peak_year_count` | Count in peak year |
| `peak_year_share` | peak_year_count / total_cell_count |
| `peak_month` | Month (YYYY-MM) with max count (if ≥3 days in month) |

**Example interpretation (E8-like cell, 2020s cluster):**

```
Peak year:     2025  (41 / 95 cell days = 43%)
Peak month:    2025-08  (12 days)
```

**No optimization** — fixed windows only.

---

### 3. Did it cluster around specific episodes?

**Definition:** Overlap between the state's occurrence dates and pre-registered episode windows (E1–E8).

**Episode window:** For each episode `E`:

```
window(E) = [primary_date − window_days, primary_date + window_days]
            ∪ anchor dates ± window_days
```

Use existing `Episode.window_days` and `anchors` from `episodes.py`.

**Metrics per episode:**

| Metric | Definition |
|--------|------------|
| `days_in_window` | Count of cell occurrence dates inside window(E) |
| `overlap_pct` | days_in_window / total_cell_count × 100 |
| `episode_density` | days_in_window / window_trading_days(E) |

**Episode overlap report (ranked):**

```
Episode overlap (composite cell):
  E1 GFC/Lehman     21 days  (60% of cell)  window 2008-08-16..2008-10-10
  E5 COVID          14 days  (40% of cell)  window 2020-02-15..2020-04-22
  E3 2015 China      0 days   (0%)
```

**Cluster verdict (rule-based, descriptive):**

| Verdict | Rule |
|---------|------|
| **Episode-clustered** | ≥40% of cell days fall inside any single episode window |
| **Multi-episode** | ≥25% in two or more non-overlapping episode windows |
| **Episode-scattered** | <10% in any episode window |

**No claim:** Overlap ≠ causation. Episodes are **narrative landmarks**, not triggers.

**Link:** `umsm report episode E1` for human narrative; timeline only reports counts.

---

### 4. Did frequency change by decade?

**Definition:** Compare cell occurrence **rate** across decades relative to decade corpus size.

**Decade bucket:** Same as A2 — `1980s`, `1990s`, … `2020s` from `YYYY-MM-DD`.

**Metrics per decade:**

| Metric | Formula |
|--------|---------|
| `count` | Matching days in decade |
| `decade_corpus` | Total snapshot days in decade |
| `decade_rate` | count / decade_corpus × 100 |
| `vs_corpus_rate` | decade_rate / full_corpus_rate (ratio) |

**Display:**

```
Decade breakdown (composite cell):
  Decade    Count   Rate(% of decade)   vs corpus avg
  1980s        0         0.00%              0.00x
  1990s        0         0.00%              0.00x
  2000s       21         0.08%              0.86x
  2010s        0         0.00%              0.00x
  2020s       74         0.31%              3.33x
```

**Interpretation label (descriptive):**

| Pattern | Rule |
|---------|------|
| **Decade-concentrated** | One decade holds ≥70% of cell days |
| **Multi-decade** | No decade >50% |
| **Emerging** | First occurrence in latest decade AND ≥80% of days in that decade |

E8 (2026 query) is expected **Emerging** — state essentially absent before 2020s.

---

### 5. Did rarity change through time?

**Definition:** Compare how **common** the cell was in different eras — not a new rarity formula, but **time-sliced** application of A2 classification.

**Pre-registered era splits:**

| Era | Span |
|-----|------|
| **Full corpus** | 1986 → latest (A2 baseline) |
| **Pre-query half** | Corpus start → midpoint before query |
| **Post-first** | First occurrence → query date |
| **Trailing 5 years** | Query date − 5y → query date |

**Per-era metrics:**

| Metric | Definition |
|--------|------------|
| `era_count` | Cell days in era |
| `era_corpus` | Snapshot days in era |
| `era_frequency_pct` | era_count / era_corpus × 100 |
| `era_class` | A2 `classify_rarity(era_frequency_pct)` |

**Rarity drift label:**

| Label | Condition |
|-------|-----------|
| **Stable** | era_class same in all eras (±1 tier) |
| **Increasing** | Post-first class strictly more common than pre-first |
| **Decreasing** | Post-first class strictly rarer |
| **Emerging** | Zero pre-first; non-zero post-first |

**Example:**

```
Rarity through time:
  Full corpus:     0.93%  Common
  Pre-2008:        0.00%  (absent)
  2008–2019:       0.05%  Very Rare
  2020–query:      2.10%  Very Common  →  Increasing / Emerging
```

**Forbidden:** "Rarity implies opportunity" or forward base rates.

---

### 6. Are there long droughts or bursts?

**Definition:** Structure of **gaps** and **streaks** between consecutive occurrence dates on the trading-day calendar.

**Streak (burst component):**

| Metric | Definition |
|--------|------------|
| `longest_streak` | Max consecutive trading days with cell match |
| `streak_count` | Number of distinct streaks (gap > 1 trading day breaks streak) |
| `mean_streak_length` | total_cell_days / streak_count |

**Drought (absence component):**

| Metric | Definition |
|--------|------------|
| `longest_absence` | Max trading days between consecutive occurrences (gap − 1) |
| `mean_gap` | Mean trading-day gap between occurrences |
| `current_streak` | Consecutive days ending at query date (if query matches cell) |
| `days_since_last` | Trading days since previous occurrence before query (0 if first) |

**Burst cluster (optional summary):**

Group streaks separated by absence ≥ **30 trading days** into named clusters `C1, C2, …`:

```
Bursts and droughts:
  Longest streak:     18 days  (2025-07-10 .. 2025-08-04)
  Longest absence:    4,812 td  (1990-01-02 .. 2008-08-20)
  Streaks:            3 clusters
    C1: 2008-08-21 .. 2008-10-31  (21 days)
    C2: 2020-03-02 .. 2020-04-20  (14 days)
    C3: 2025-02-24 .. 2026-06-24  (60 days, includes query)
```

**Calendar note:** Gaps use **corpus trading days** (snapshot dates present), not calendar days — consistent with daily snapshots.

**Staleness caveat:** Long streaks may reflect **unchanged monthly macro labels** forward-filled on daily calendar, not 18 independent state changes.

---

## CLI concepts

### Commands

```bash
# Timeline for latest snapshot's composite cell
python -m umsm atlas timeline

# Timeline for a specific query date
python -m umsm atlas timeline-date 2026-06-24
```

### Optional flags (A3 v1.1 — spec only)

| Flag | Purpose |
|------|---------|
| `--json` | Machine-readable output for notebooks |
| `--yearly` | Include per-year count table |
| `--episodes-only` | Suppress streak math; episode overlap only |

**A3 v1:** text output only, full report.

### Error cases

| Condition | Message |
|-----------|---------|
| No snapshots | Same as A0/A2 |
| Unknown date | `No snapshot for date: YYYY-MM-DD` |
| Cell count = 1 | Timeline valid; streak/absence sections note singleton |
| Cell count = 0 | Should not occur if query date valid |

---

## Output specification (text)

### Header

```
UMSM Market State Atlas (A3) - state timeline
Historical distribution only. Not a forecast. Not trading advice.

Query date:     2026-06-24
Composite cell: growth_contraction | L1=expansion, L2=slowdown, ...
                L5=fragmented | dissent=L1-L3, L3-L6
Total matches:  95 / 10208 corpus days (0.93%)
```

### Section 1 — Occurrence bounds

```
First occurrence:   2025-02-24
Last occurrence:    2026-06-24  (includes query)
Span:               1.3 years
Absent before first: 39.4 years of corpus
```

### Section 2 — Peak frequency

```
Peak year:   2025  (41 days, 43% of cell)
Peak month:  2025-08  (12 days)
```

### Section 3 — Decade breakdown

(Table as §4 above)

### Section 4 — Episode overlap

(Ranked table as §3 above + cluster verdict)

### Section 5 — Rarity through time

(Era table as §5 above + drift label)

### Section 6 — Streaks and droughts

(Burst cluster list as §6 above)

### Section 7 — Occurrence timeline (compact)

**Yearly histogram** (ASCII):

```
Year   |████████████████████| 41
2024   |██| 2
2025   |████████████████████| 41
2026   |████████████| 24
```

Or **sparse date list** when count ≤ 20:

```
Occurrences: 2008-08-21, 2008-08-22, ... (35 total)
```

**Rule:** If count > 40, show yearly histogram only; if ≤ 40, show full date list + histogram.

---

## Integration plan

| Surface | Integration |
|---------|-------------|
| `atlas rarity` | Cross-link hint: "See: umsm atlas timeline-date DATE" |
| `atlas explain-*` | Optional compact timeline block (peak year, episode verdict, longest drought) — A3.1 |
| `report episode` | Episode doc unchanged; timeline cites episode IDs |
| Static export | Optional `docs/validation_artifacts/atlas/timeline_*.json` — deferred |

---

## Work packages (execution outline)

| WP | Task | Output |
|----|------|--------|
| **A3-0** | Approve this plan | Signed plan |
| **A3-1** | `TimelineIndex` extending `StateFrequencyIndex` | `umsm/atlas/timeline.py` |
| **A3-2** | Streak/gap engine on sorted dates | Unit tests |
| **A3-3** | Episode overlap engine | Uses `list_episodes()` |
| **A3-4** | Era rarity slices | Reuse `classify_rarity` |
| **A3-5** | CLI + formatters | `timeline`, `timeline-date` |
| **A3-6** | `docs/ATLAS_A3_REPORT.md` | Spot checks E1, E5, E8 |
| **A3-7** | Explain integration (optional) | Compact block |

**Layer changes:** None. **New estimators:** None.

---

## Gates (A3 entry)

| Gate | Requirement |
|------|-------------|
| **G-TIME-1** | A2 shipped and tested |
| **G-TIME-2** | Mission lock acknowledged — no outcome panels |
| **G-TIME-3** | Episode registry frozen (E1–E8) |
| **G-TIME-4** | Streak/gap definitions pre-registered in this doc before code |

---

## Validation (post-implementation)

| Check | Expected |
|-------|----------|
| E8 query | Emerging, 2020s-only, zero pre-2020 |
| E1 Lehman cell | Peak 2008, high E1 overlap |
| E5 COVID-adjacent cell | E5 window overlap > 0 |
| Singleton cell | Streak=1, absence=N/A |
| Full corpus cell | Longest absence small |

Human spot-check via usage review extension (optional).

---

## Risks

| Risk | Mitigation |
|------|------------|
| Monthly macro → artificial streaks | Staleness caveat in output |
| Episode overlap over-interpreted | Verdict labels descriptive; link to episode docs |
| Timeline implies prediction | Header + mission lock copy |
| Sparse cells → empty decades | Show zeros explicitly |
| 10k date list in CLI | Histogram threshold rule |
| E8 "emerging" misread as bullish | No action language |

---

## Success criteria

| Criterion | Measure |
|-----------|---------|
| User sees when state first appeared | CLI spot-check |
| Peak year identifiable | Lehman cell → 2008 |
| Episode overlap ranked | E1/E5 non-zero for stress cells |
| Decade table sums to cell count | Unit test |
| Longest absence computed | Gap across 1986–2008 for E8-like |
| No forecast language | Copy review |

---

## Mission compliance

| Requirement | Plan alignment |
|-------------|----------------|
| Historical context only | All metrics backward-looking |
| No forecasts | No forward panels or "what happens after" |
| No returns | No price/return columns |
| No alpha claims | Frequency/streak vocabulary only |
| No layer changes | Read-only from `system_snapshots` |
| No `mve/` changes | None |
| No code in this deliverable | Planning document only |

---

## References

- `docs/PHASE_4_MARKET_STATE_ATLAS_PLAN.md`
- `docs/ATLAS_A0_REPORT.md`
- `docs/ATLAS_A2_REPORT.md`
- `docs/UMSM_MISSION_LOCK.md`
- `docs/STALENESS_POLICY.md`
- `docs/episodes/README.md`
- `umsm/atlas/rarity.py` — `dates_by_cell`, decade counts
- `umsm/snapshot/episodes.py` — E1–E8 windows
