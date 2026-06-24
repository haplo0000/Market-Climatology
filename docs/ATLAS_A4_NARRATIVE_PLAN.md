# Atlas A4 Plan — Human-Readable Market-State Narrative

**Status:** Planning only — no implementation  
**Goal:** Convert Atlas outputs (A0–A3) into a **concise human-readable market-state narrative** — one screen of plain language a researcher can read without parsing tables  
**Mission:** Historical context only (`docs/UMSM_MISSION_LOCK.md`)  
**Prerequisites:** Atlas A0 (analogs), A1 (explain), A2 (rarity), A3 (timeline), stabilization `report explain`

**Out of scope:** Forecasts, trading, alpha claims, new layers, learning, weight tuning, `mve/` modifications, LLM training on outcomes, code (this document only).

**Deliverable after execution (not now):** `docs/ATLAS_A4_REPORT.md` + `umsm atlas narrative` / `narrative-date`

---

## Executive summary

Atlas today produces **structured intelligence** — similarity scores, rarity tables, timeline histograms. A4 adds a **narrative layer**: templated prose assembled from existing Atlas fields, aligned with `report explain` tone.

```
Query snapshot  →  Atlas bundle (state + analogs + rarity + timeline)
                         ↓
              rule-based narrative composer (no ML)
                         ↓
              1–3 paragraph market-state brief — retrospective only
```

The narrative answers: *What state are we in? How unusual is it? Have we seen this before? What does history suggest about its footprint?*

It does **not** answer: *What happens next? Should I trade?*

---

## Design principles

| Principle | Rule |
|-----------|------|
| **Compose, don't invent** | Every sentence maps to an Atlas field or snapshot layer |
| **No new estimators** | Narrative reads A0–A3 + fingerprint only |
| **No learning** | Fixed templates and thresholds pre-registered |
| **Honest uncertainty** | Staleness and monthly-macro caveats inline |
| **Dissent preserved** | Fear-vs-uptrend splits stated, not smoothed |
| **Episode names, not causation** | "Overlaps E1 window" not "because of Lehman" |

---

## Input bundle (A4 composer)

| Source | Fields used |
|--------|-------------|
| **Fingerprint** | Regime, phases, L5, dissent, coherence bucket |
| **A2 rarity** | Composite count, class, percentile |
| **A3 timeline** | First/last, peak year, decade pattern, episode verdict, rarity drift, longest absence |
| **A0 analogs** | Top-3 dates + similarity (not returns) |
| **A1 explain** | Optional: top analog match summary |
| **Staleness** | Macro staleness class (from fingerprint) |

**Forbidden inputs:** forward returns, vol, drawdown, forecast composer, skill scores.

---

## Narrative structure (four blocks)

### Block 1 — State summary (2–3 sentences)

**Purpose:** What the market state *is* on the query date.

**Template pattern:**

> On {date}, UMSM reads **{regime}**: {L1 phase natural language}, {L2}, {L3}, {L4}, and price {L6}. L5 is **{L5 phase}** (coherence {bucket}). {Dissent sentence}.

**Dissent sentence rules:**

| Condition | Text |
|-----------|------|
| Empty dissent | "Layers read without registered polarity opposition." |
| L3–L6 only | "Sentiment and price disagree (L3–L6 dissent)." |
| Multi-pair | "Multiple layer pairs oppose: {pairs}." |

**Staleness suffix (if macro_stale):**

> "Macro layers (L2–L4) may reflect monthly releases forward-filled on the daily calendar."

---

### Block 2 — Rarity and timeline (2–3 sentences)

**Purpose:** How unusual and how it sits in history.

**Template pattern:**

> This exact state combination occurred **{count}** times ({frequency}%, **{class}**) across {corpus} trading days. It first appeared on **{first}**{absent clause}. {Decade pattern sentence}. {Rarity drift sentence}.

**Absent clause (if absent_years > 5):**

> " — absent for the first {N} years of the corpus"

**Decade pattern sentences:**

| Pattern | Text |
|---------|------|
| Emerging | "It is essentially a **recent** configuration, concentrated in the {decade}s." |
| Decade-concentrated | "Occurrences cluster in the **{decade}s** ({share}% of hits)." |
| Multi-decade | "Occurrences span multiple decades without a single dominant period." |
| Mixed | "Occurrences appear in {decades list} with no single dominant decade." |

**Rarity drift sentences:**

| Drift | Text |
|-------|------|
| Emerging | "Frequency has **increased materially** in the post-first era vs earlier corpus." |
| Increasing | "This state has become **more common** in recent history." |
| Decreasing | "This state has become **less common** in recent history." |
| Stable | "Historical frequency has been **stable** across eras." |

---

### Block 3 — Historical analogs (2 sentences)

**Purpose:** Retrospective resemblance without prediction.

**Template pattern:**

> The closest historical matches are **{date1}** (similarity {s1}), **{date2}** ({s2}), and **{date3}** ({s3}). {Analog characterization}.

**Analog characterization rules:**

| Condition | Text |
|-----------|------|
| All top-3 same year | "All three fall in {year} — a tight cluster." |
| Span ≥ 20 years | "Matches span {N} years of history." |
| Top match same dissent | "Top match shares the same dissent structure." |
| Phase match, dissent differs | "Top match shares phases but **dissent differs** — interpret with caution." |

**Forbidden:** "Markets rallied after…" or any forward outcome.

---

### Block 4 — Episode and footprint context (1–2 sentences)

**Purpose:** Connect to named stress library when relevant.

**Template pattern (episode-clustered):**

> **{overlap_pct}%** of occurrences fall inside the **{episode_id}** ({name}) episode window — a stress-episode cluster, not a forecast.

**Template pattern (episode-scattered):**

> Occurrences are **not concentrated** around pre-registered stress episodes ({verdict}).

**Drought/burst one-liner (if longest_absence > 500 td):**

> The longest gap between occurrences is **{N} trading days** — this state can go long periods without appearing.

---

## Closing disclaimer (fixed)

> *This is retrospective market-state description from UMSM snapshots. It is not a forecast, trade recommendation, or alpha claim.*

---

## CLI concepts

```bash
python -m umsm atlas narrative
python -m umsm atlas narrative-date DATE
```

### Optional flags (A4 v1.1)

| Flag | Purpose |
|------|---------|
| `--brief` | Block 1 + 2 only |
| `--full` | All blocks + bullet appendix |
| `--markdown` | Markdown output for docs |

**A4 v1:** plain text, full four blocks + disclaimer.

---

## Integration plan

| Surface | Integration |
|---------|-------------|
| `atlas explain-*` | Optional narrative preamble (A4.1) |
| `report explain` | Cross-link: "See `umsm atlas narrative-date DATE`" |
| `atlas timeline` | Footer hint to narrative |
| Usage review | Human readability scoring |

---

## Template engine (implementation sketch)

| Component | Approach |
|-----------|----------|
| **Composer** | `umsm/atlas/narrative.py` — pure functions |
| **Templates** | Python f-strings / small dict lookup — no Jinja dependency |
| **Tests** | Golden-file strings for E1, E8 query fixtures |
| **i18n** | English only v1 |

**No LLM** in v1. Optional LLM *rephrasing* is explicitly out of scope unless usage review demands it (would require separate mission amendment).

---

## Natural-language phase map

Reuse polarity-aware phrasing from `report explain` where possible:

| Layer | Phase | Phrase fragment |
|-------|-------|-----------------|
| L1 | expansion | "credit expansion" |
| L1 | contraction | "credit contraction" |
| L3 | fear | "elevated fear" |
| L6 | uptrend | "uptrending price" |
| L6 | downtrend | "downtrending price" |

Centralize in `narrative_lexicon.py` (spec) — read from existing explain helpers if available to avoid drift.

---

## Work packages

| WP | Task | Output |
|----|------|--------|
| **A4-0** | Approve this plan | Signed plan |
| **A4-1** | Narrative lexicon + template registry | `narrative.py` |
| **A4-2** | Bundle collector (calls A0–A3 internally) | No duplicate DB logic |
| **A4-3** | CLI | `narrative`, `narrative-date` |
| **A4-4** | Golden tests E1, E8 | `test_atlas_a4.py` |
| **A4-5** | `docs/ATLAS_A4_REPORT.md` | Spot checks |
| **A4-6** | Explain preamble (optional) | One paragraph lead-in |

---

## Gates

| Gate | Requirement |
|------|-------------|
| **G-NARR-1** | A3 complete |
| **G-NARR-2** | Template map approved before code |
| **G-NARR-3** | Copy review — no forbidden words (buy, sell, rally, crash ahead) |
| **G-NARR-4** | Every sentence traceable to source field (audit table in report) |

---

## Validation

| Check | Expected |
|-------|----------|
| E8 narrative | Mentions fear vs uptrend, emerging, 2020s |
| E1 narrative | Mentions E1 overlap if querying Lehman cell |
| No outcome language | Regex lint on output |
| Staleness caveat | Present when macro_stale |
| Length | ≤ 400 words default |

---

## Risks

| Risk | Mitigation |
|------|------------|
| Narrative over-simplifies dissent | Multi-pair rule; link to explain |
| Sounds like forecast | Fixed disclaimer; banned phrase list |
| Template drift from explain | Shared lexicon |
| Users want LLM polish | Defer; mission lock |
| Redundant with `report explain` | Narrative = Atlas-centric brief; explain = layer detail |

---

## Success criteria

| Criterion | Measure |
|-----------|---------|
| Non-builder reads E8 narrative | Usage review comprehension |
| Zero forward-looking sentences | Automated lint |
| All blocks populated for standard query | CLI test |
| Traceability table in A4 report | Audit |

---

## Mission compliance

| Requirement | Plan alignment |
|-------------|----------------|
| Historical context only | All blocks backward-looking |
| No forecasts | Banned phrases + disclaimer |
| No trading / alpha | No action language |
| No new layers | Read-only composition |
| No learning | Fixed templates |
| No code in this deliverable | Planning only |

---

## References

- `docs/ATLAS_A0_REPORT.md`
- `docs/ATLAS_A2_REPORT.md`
- `docs/ATLAS_A3_REPORT.md`
- `docs/ATLAS_A3_TIMELINE_PLAN.md`
- `docs/UMSM_MISSION_LOCK.md`
- `docs/USER_GUIDE.md`
- `umsm/snapshot/report.py` — explain tone reference
