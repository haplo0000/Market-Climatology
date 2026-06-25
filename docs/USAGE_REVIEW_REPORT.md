# UMSM & Atlas Usage Review Report

**Status:** Human-utility review — no code, no layer changes, no tuning  
**Authority:** `docs/USAGE_REVIEW_PLAN.md`, `docs/UMSM_MISSION_LOCK.md`  
**Method:** Maintainer-led review of live CLI outputs (2026-06-24 corpus, 10,208 snapshots)  
**Dates reviewed:** 8 requested (+ nearest trading day note for one failure)

**Verdict (brutally honest):** Atlas is **useful as a structured stress-state index** on dates where layers disagree (dissent, fragmented L5) and where episode windows align. It is **weak as a standalone “understand the market” product** on crisis weeks when monthly macro/sentiment labels lag reality. The **A4 narrative is the right default entry point**, but it currently **over-repeats** rarity/timeline/nearest content and **under-explains** when outputs are misleading. A human operator would still need headlines, calendars, and episode markdown to trust the read.

---

## 1. Review method

For each date, the following commands were run:

| Output | Command |
|--------|---------|
| Snapshot summary | `python -m umsm snapshot date DATE` |
| Atlas narrative | `python -m umsm atlas narrative-date DATE` |
| Rarity | `python -m umsm atlas rarity-date DATE` |
| Timeline | `python -m umsm atlas timeline-date DATE` |
| Analog cluster | `python -m umsm atlas nearest-date DATE` |

No thresholds, layers, or `mve/` were modified. Assessment is qualitative against public market memory and episode docs (`docs/episodes/`).

**Data gap:** `2022-10-15` has **no snapshot** (Saturday, non-trading day). Nearest trading day `2022-10-14` is noted in §2.7 but **not scored** as a substitute.

---

## 2. Per-date findings

### 2.1 2008-09-15 (Lehman / E1)

| Field | Value |
|-------|-------|
| **Regime** | liquidity_contraction |
| **Phases** | L1 late_cycle, L2 slowdown, L3 fear, L4 deteriorating, L6 downtrend |
| **L5** | redundant (high coherence), dissent **none** |
| **Rarity** | Uncommon — 35 days (0.34%) |
| **Timeline** | Mixed; peak 2008-09; first 2008-08-21 |
| **Analog cluster** | Tight 2008 cluster (Sep 2–4…), all similarity 0.95 |
| **Episode overlap** | **E1 60%** — Episode-clustered |

**A. Consistent with known conditions?** **Mostly yes** on fear, deteriorating activity, downtrend, liquidity contraction. **No** on “clean” read — zero dissent despite classic stress is surprising; L2 **slowdown** not contraction is softer than GFC narrative.

**Useful:** Stress tuple + E1 overlap; rarity “uncommon” is memorable.

**Ignored:** Why no dissent; L1 still late_cycle not contraction; macro staleness caveat is generic.

**Redundant:** Narrative §B repeats rarity + timeline; nearest lists 10 near-identical September days.

**Missing:** Link to E1 episode doc; explicit “this is Lehman week” without operator knowing E1.

---

### 2.2 2011-08-08 (US downgrade / E2)

| Field | Value |
|-------|-------|
| **Regime** | liquidity_expansion |
| **Phases** | L1 expansion, L2 expansion, L3 **fear**, L4 **strong**, L6 range |
| **L5** | mixed; dissent L1-L3, L2-L3, L3-L4 |
| **Rarity** | Uncommon — 23 days (0.23%) |
| **Timeline** | Emerging / decade-concentrated 2010s; peak 2011-08 |
| **Analog cluster** | Tight 2011 cluster |
| **Episode overlap** | **E2 52%** — Episode-clustered |

**A. Consistent?** **Partially.** Fear + strong macro + range price **matches** “risk-off without full macro break” (episode narrative). **Regime label “liquidity expansion”** feels wrong intuitively on downgrade day — operator must lean on **dissent**, not regime.

**Useful:** Multi-pair dissent summary; E2 overlap; narrative prose on opposing layers.

**Ignored:** Regime classifier vs intuitive “risk-off.”

**Redundant:** Three “historical twin” lines saying the same thing.

**Missing:** One-line plain English: “macro OK, sentiment scared.”

---

### 2.3 2015-08-24 (China/oil / E3)

| Field | Value |
|-------|-------|
| **Regime** | growth_contraction |
| **Phases** | L1 expansion, L2 slowdown, L3 **optimism**, L4 weak, L6 range |
| **L5** | fragmented; dissent L1-L4, L3-L4 |
| **Rarity** | Uncommon — 27 days (0.26%) |
| **Timeline** | Decade-concentrated 2010s (85%); first 2001-05-22 |
| **Analog cluster** | Top match **2001-05-22** (not 2015) |
| **Episode overlap** | E3 **22%** — Partial only |

**A. Consistent?** **Poor.** L3 **optimism** on China devaluation / vol shock week is **not credible** to a human without heavy staleness explanation. Fragmented L5 + weak L4 partially salvage.

**Useful:** Dissent pairs; weak L4; partial E3 overlap stat.

**Ignored:** Sentiment phase obviously stale for the week.

**Redundant:** “Emerging” / “increased materially” boilerplate.

**Missing:** Prominent **staleness warning** when L3 contradicts known event; E3 anchor 2015-08-24 is 24th but cell peaks July — operator confusion.

---

### 2.4 2018-12-24 (Fed scare / E4)

| Field | Value |
|-------|-------|
| **Regime** | growth_contraction |
| **Phases** | L1 expansion, L2 slowdown, L3 **optimism**, L4 strong, L6 **downtrend** |
| **L5** | fragmented; dissent L1-L6, L3-L6, L4-L6 |
| **Rarity** | Uncommon — 19 days (0.19%) |
| **Timeline** | Emerging; first 2018-12-21 only |
| **Analog cluster** | Tight Dec 2018 cluster |
| **Episode overlap** | **E4 100%** — Episode-clustered |

**A. Consistent?** **Mixed.** L6 downtrend + multi dissent fits Fed/tightening scare. L3 optimism again **fights** human memory; **E4 100% cell overlap** is a strong Atlas artifact (cell defined by this window).

**Useful:** Episode overlap; price vs sentiment dissent; very tight analog window.

**Ignored:** Why optimism label persists.

**Redundant:** Full rarity table if narrative already read.

**Missing:** “Price down, sentiment label stale” explicit callout.

---

### 2.5 2020-03-20 (COVID crash week / E5)

| Field | Value |
|-------|-------|
| **Regime** | liquidity_contraction |
| **Phases** | L1 late_cycle, L2 **expansion**, L3 **optimism**, L4 weak, L6 range |
| **L5** | fragmented; dissent L2-L4, L3-L4 |
| **Rarity** | **Very Rare** — 5 days (0.05%) |
| **Timeline** | Emerging; peak 2020-03; first 2020-03-16 |
| **Analog cluster** | Tight Mar 16–18 cluster |
| **Episode overlap** | **E5 100%** — Episode-clustered |

**A. Consistent?** **No for human operator without context.** Episode doc E5 **already admits** L2 expansion + L3 optimism on crash week (monthly lag). Atlas **correctly** reports state; narrative **fails operator trust** if read cold. Fragmented L5 + weak L4 + dissent are the only honest stress signals.

**Useful:** Very rare classification; E5 100% overlap; dissent pairs; matches episode markdown.

**Ignored:** That the headline state sounds bullish.

**Redundant:** Analog list = consecutive crash week days (no insight).

**Missing:** **Front-loaded staleness alert**; pointer to E5 doc; “do not read L3 literally this week.”

---

### 2.6 2022-10-15 (requested — unavailable)

| Field | Value |
|-------|-------|
| **Snapshot** | **None** (non-trading day) |
| **All Atlas commands** | Error: no snapshot |

**Note:** Nearest trading day `2022-10-14` exists (fear, downtrend, fragmented, dissent L3-L4/L4-L6) — more plausible for late-2022 tightening than COVID/2015 optimism cases, but **not reviewed as substitute**.

**A. Consistent?** N/A — **operator friction**: no graceful “nearest trading day” hint in error message.

---

### 2.7 2023-03-13 (SVB week / E7)

| Field | Value |
|-------|-------|
| **Regime** | liquidity_contraction |
| **Phases** | L1 late_cycle, L2 slowdown, L3 **caution**, L4 weak, L6 range |
| **L5** | mixed; dissent **none** |
| **Rarity** | Uncommon — 49 days (0.48%) |
| **Timeline** | Mixed; peak **1991** (45%), recent peak 2023-03 |
| **Analog cluster** | Top matches **1990-01-15** cluster |
| **Episode overlap** | E7 **31%** — Partial |

**A. Consistent?** **Weak.** Caution + range + no dissent undersells bank stress. E7 partial overlap is directionally OK. **1990 analogs** are technically correct for composite cell but **useless** to a human thinking about SVB.

**Useful:** E7 overlap; weak L4; liquidity contraction regime.

**Ignored:** Why no dissent on bank stress week; misleading analog decade.

**Redundant:** “Emerging” rarity drift on a cell that peaked in 1991.

**Missing:** Analog **diversity** rule in narrative; “closest *recent* analog.”

---

### 2.8 2026-06-24 (E8 latest sanity)

| Field | Value |
|-------|-------|
| **Regime** | growth_contraction |
| **Phases** | L1 expansion, L2 slowdown, L3 **fear**, L4 stable, L6 **uptrend** |
| **L5** | fragmented; dissent L1-L3, L3-L6 |
| **Rarity** | Common — 95 days (0.93%) |
| **Timeline** | Emerging; all hits in 2020s; first 2025-02-24 |
| **Analog cluster** | Tight 2025 cluster |
| **Episode overlap** | E8 **1%** — Episode-scattered |

**A. Consistent?** **Yes — best case.** Fear vs uptrend + fragmented L5 is exactly the documented E8 split. This is the state Atlas was designed to describe.

**Useful:** Entire narrative §A; dissent callout; rarity “common” vs intuitive “weird market.”

**Ignored:** E8 episode overlap tiny (cell broader than E8 anchor).

**Redundant:** Three 2025 twins.

**Missing:** “What changed since prior day” (not in scope but operators ask).

---

## 3. Cross-cutting answers (A–E)

### A. Does the narrative feel consistent with known market conditions?

| Rating | Dates |
|--------|-------|
| **Strong** | 2026-06-24 |
| **Acceptable with caveats** | 2008-09-15, 2011-08-08, 2018-12-24 |
| **Poor cold-read** | 2015-08-24, 2020-03-20 |
| **Weak** | 2023-03-13 |
| **N/A** | 2022-10-15 |

**Pattern:** Consistency rises when **dissent + fragmented L5** surface internal conflict. Consistency collapses when **monthly L2/L3** lag fast-moving weeks — staleness caveat is too buried.

### B. What information was useful?

1. **Layer phase tuple** in one view (especially L3 vs L6 opposition).  
2. **Dissent pair list** — fastest path to “what’s fighting what.”  
3. **Episode overlap %** when ≥40% (E1, E2, E4, E5).  
4. **Composite rarity count** — “how often does this exact combo appear?”  
5. **Peak year/month** — when it clusters in time.  
6. **L5 phase** (fragmented vs redundant) as integration summary.  
7. **Regime** when it aligns with intuition (Lehman, SVB liquidity contraction).  
8. **Very Rare** label (COVID cell) — statistically interesting even when labels lag.  
9. **Staleness caveat** (when noticed) — explains optimism-on-crash paradox.  
10. **Single-screen A4 narrative** vs running four commands manually.

### C. What information was ignored?

- **Layer confidence** (all high; never surfaces).  
- **L6 vs headline news** on crash weeks (range label vs violent moves).  
- **Why composite cell includes L5/dissent** — operators don’t know cell key.  
- **Episode markdown narratives** — CLI cites E1/E5 IDs but not stories.  
- **Invalid dates** (weekends) — silent failure.  
- **Cross-episode distinction** when cell spans 2008 + 2020 (Lehman cell).  
- **Analog recency** — 1990 matches ranked above 2023 for SVB.

### D. What felt redundant?

1. **Narrative §B** vs separate `rarity` + `timeline` commands (~70% overlap).  
2. **Section A field list + prose paragraph** — same facts twice.  
3. **Top-3 analog lines** — identical “historical twin” wording.  
4. **`nearest` top-10** vs narrative top-3 — same adjacent days.  
5. **“Emerging” / “increased materially”** on almost every date.  
6. **Rarity dimension breakdown** (regime, L5, dissent marginals) after narrative.  
7. **Percentile rank** alongside frequency % — double abstraction.  
8. **Macro staleness boilerplate** on every date including when not explanatory.  
9. **`explain-nearest`** if operator already ran narrative (A3/A2 blocks).  
10. **Regime in snapshot + narrative + nearest header**.

### E. What felt missing?

1. **Trust banner** on stale macro weeks: “L3/L2 may not reflect this week.”  
2. **Nearest trading day** suggestion for bad dates.  
3. **Recent analog filter** (e.g. “latest analog within 5y”).  
4. **One-line episode label** (“Lehman week”) without registry knowledge.  
5. **What changed** since previous snapshot.  
6. **Interpretation guide** for dissent (L3-L6 alone is common).  
7. **Human summary score** — “stress / mixed / calm” without forecasting.  
8. **Comparison mode** — two dates side by side.  
9. **Explicit “misleading if read literally”** flag when L3 optimism + crisis episode overlap.  
10. **Weekend/holiday calendar** awareness in CLI.

---

## 4. Top 10 useful outputs (ranked)

| Rank | Output | Why |
|------|--------|-----|
| 1 | **A4 narrative §A (state + dissent)** | Fastest operator scan; best on E8-style splits |
| 2 | **Episode overlap % + verdict** (A3 / narrative §D) | Links state to named history |
| 3 | **Dissent pair list** | Actionable structure |
| 4 | **L5 fragmented/redundant + coherence bucket** | Integration at a glance |
| 5 | **Composite cell frequency + class** (A2) | “How weird is this combo?” |
| 6 | **Peak year/month** (A3) | Temporal clustering |
| 7 | **Snapshot layer line** (`snapshot date`) | Ground truth phases |
| 8 | **E5/E1 100% episode window hit** | Validates corpus against known crises |
| 9 | **Staleness caveat** (when applicable) | Explains COVID/2015 paradox |
| 10 | **Timeline decade breakdown** | Long-run footprint (Lehman 2000s+2020s) |

---

## 5. Top 10 least useful outputs (ranked)

| Rank | Output | Why |
|------|--------|-----|
| 1 | **Top-10 nearest list** (adjacent 0.95 twins) | No diversity; obvious consecutive days |
| 2 | **“Historical twin” ×3** in narrative | Copy-paste noise |
| 3 | **Percentile rank** | Confusing vs frequency % |
| 4 | **“Emerging” rarity drift** (default everywhere) | Loses meaning |
| 5 | **1990 analogs for 2023 SVB** | Technically correct, operator-misleading |
| 6 | **Regime alone** (2011 liquidity expansion) | Wrong intuitive read |
| 7 | **Rarity dimension marginals** (post-narrative) | Too much for one session |
| 8 | **L3 optimism on 2015/2020** (unqualified) | Damages trust |
| 9 | **Burst cluster detail** on short cells | Overkill for 5-day COVID cell |
| 10 | **Empty error on 2022-10-15** | Dead end for operator |

---

## 6. Redundancy findings

| Finding | Severity | Recommendation (docs/UX only) |
|---------|----------|--------------------------------|
| Narrative ≈ rarity + timeline + 3 nearest | **High** | **`atlas narrative` as default**; deprecate manual 4-command workflow in `USER_GUIDE` |
| A4 §A bullets + paragraph | Medium | Keep bullets **or** prose, not both |
| explain-nearest duplicates A2+A3 blocks | Medium | Point operators to narrative first |
| Shared boilerplate (staleness, footer, Emerging) | Medium | Show staleness **only** when macro_stale or episode-clustered crisis |
| Snapshot vs narrative layer list | Low | Snapshot for IDs; narrative for reading |

---

## 7. Missing-information findings

| Gap | Impact | Recommendation (docs/UX only) |
|-----|--------|--------------------------------|
| Monthly macro lag on fast crises | **Critical trust** | Document in `USER_GUIDE` + narrative **lead sentence** when E5-like |
| No trading-day fallback | High | Error message: “Try 2022-10-14” |
| Analog recency | High | Document limitation; future diversity is architecture — **out of scope here** |
| Episode stories not inlined | Medium | Narrative §D: one sentence from `docs/episodes/` |
| No “misleading literal read” flag | Medium | Rule-based sentence when L3 positive + fear episode |
| Confidence unused | Low | Mention in usage doc as future reporting priority |

---

## 8. Recommended improvements (no architecture change)

**Documentation / operator workflow only:**

1. **`USER_GUIDE`:** Single entry — `umsm atlas narrative-date DATE`; other atlas commands as “advanced.”  
2. **`USER_GUIDE`:** Crisis-week staleness essay (COVID, 2015) referencing E5/E3 episode docs.  
3. **Narrative copy (future, not this task):** Lead with dissent; demote regime when dissent present.  
4. **Narrative copy:** Replace repeated “historical twin” with one diverse sentence.  
5. **CLI errors:** Suggest nearest trading day when snapshot missing.  
6. **Episode docs:** Cross-link from narrative §D (already have paths in registry).  
7. **Usage review repeat:** 3 external reviewers per `USAGE_REVIEW_PLAN` — this report is **maintainer-only**.  
8. **Do not** tune layers to fix optimism-on-crash — review confirms that is **data cadence**, not threshold bug.

---

## 9. Overall assessment

| Question | Answer |
|----------|--------|
| Is UMSM + Atlas useful to a human operator? | **Conditionally yes** — for **structural** reads (fear vs price, fragmented L5, episode overlap), not for **headline** crisis mood on stale macro weeks. |
| Is A4 narrative the right deliverable? | **Yes** — best single artifact; still needs trust guardrails. |
| Would an outsider trust COVID/2015 narratives cold? | **No** — without episode context. |
| Does Atlas replace reading the market? | **No** — and should not claim to. |
| Mission lock respected? | **Yes** — review found no forecast/trading creep; risk is **false confidence in labels**, not alpha claims. |

**Bottom line:** Ship Atlas to operators who already know the **episode calendar** and treat UMSM as a **structured disagreement map**. Do **not** ship it as a self-explanatory crisis dashboard until staleness and analog-recency limitations are visible above the fold.

---

## 10. References

- `docs/USAGE_REVIEW_PLAN.md`
- `docs/UMSM_MISSION_LOCK.md`
- `docs/ATLAS_A4_REPORT.md`
- `docs/STALENESS_POLICY.md`
- `docs/episodes/` (E1–E8)

**Review completed:** 2026-06-24 (maintainer execution of planned usage phase).
