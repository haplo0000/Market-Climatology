# UMSM Usage Review Plan

**Status:** Planning only — no implementation  
**Goal:** Evaluate whether UMSM snapshots are **useful to humans** as market-state intelligence  
**Authority:** `docs/UMSM_MISSION_LOCK.md`, `docs/STABILIZATION_PLAN.md`  
**Prerequisite:** Stabilization reporting in place (`docs/USER_GUIDE.md`)

**Out of scope:** Forecasting, composer, learning, trading, layer rule changes, `mve/` modifications, skill experiments.

**Deliverable after execution (not now):** `docs/USAGE_REVIEW_REPORT.md`

---

## Executive summary

UMSM has passed **structural** validation (2E: episodes plausible, layers active, dissent populated) and failed **predictive** validation (P3-E0, P3-E1: no incremental skill). Neither gate answers the operational question:

> *Does a human leave a UMSM session understanding the market better than before?*

This plan defines a **usage review** — qualitative and task-based evaluation of snapshot content and report outputs against human needs. It is not another statistical skill test. Success is measured in **comprehension, trust, and decision-relevant framing** — not Brier scores.

---

## Review principles

| Principle | Rule |
|-----------|------|
| **Humans first** | Reviewers are researchers, risk reviewers, or strategists — not the build team scoring its own outputs |
| **Blind where possible** | Episode tasks use dates without revealing 2E ratings until debrief |
| **No tuning** | Findings inform docs and reporting priority — not layer thresholds |
| **Honest nulls** | "Not useful" is a valid outcome |
| **Describe, don't predict** | Reviewers are told UMSM does not forecast (mission lock) |

---

## Evaluation method (proposed)

### Participants

| Cohort | n (min) | Role |
|--------|---------|------|
| **Primary** | 3 | Maintainer or domain reviewer who will actually use snapshots |
| **Secondary** | 2 | Informed outsider (macro or risk background, no build context) |
| **Optional** | 1 | Devil's advocate — skeptical of layered frameworks |

### Task battery (per participant)

| Task ID | Activity | Outputs measured |
|---------|----------|------------------|
| **T1** | Read `report explain` for **latest** date cold | Time, comprehension quiz |
| **T2** | Read `report explain-date` for **E1** (2008-09-15) | Narrative accuracy vs public record |
| **T3** | Compare **E8** (2026-06-24) explain vs raw `report latest` | Which format preferred |
| **T4** | Use `report staleness` before interpreting L2/L3 on a monthly-stale day | Did staleness change interpretation? |
| **T5** | `report range` 2020-01-01 to 2020-12-31 | Useful vs noise |
| **T6** | `report episode E5` vs episode markdown only | CLI vs static doc |
| **T7** | Open-ended: "What would you check next?" | Reveals gaps |

### Scoring rubric (per task)

| Score | Meaning |
|-------|---------|
| **+2** | Materially increased understanding; would use again |
| **+1** | Somewhat helpful; partial clarity |
| **0** | Neutral; could get same from Bloomberg/FRED headlines |
| **-1** | Misleading or confusing without heavy caveats |
| **-2** | Actively harmful (false confidence, hidden staleness) |

### Artifacts collected

- Screen recordings or written notes (voluntary)
- Completed rubric spreadsheet
- Debrief transcript (30 min per participant)

**No code required** for review execution — CLI and docs only.

---

## Question 1: What information does the snapshot provide?

### Inventory (baseline — what exists today)

| Category | Fields | Source |
|----------|--------|--------|
| **Six layer phases** | L1–L6 `phase` + `confidence` | `layer_states` |
| **Regime** | `regime_code`, `regime_confidence` | L1+L2 classifier |
| **Cross-layer structure** | L5 `quantitative_phase`, coherence, tension | L5 state |
| **Dissent** | `dissent_map` / `dissent_pairs` | L5 |
| **Staleness** | Per-layer hours + policy band | `staleness_map` |
| **Redundancy flags** | L2–L4, L3–L6 registered pairs | L5 |
| **Layer inputs** | Rule inputs (NFCI, UMCSENT, etc.) | `state_data.inputs` |
| **Context** | VIX context (L3, non-phase-driving) | L3 `context` |
| **Graph** | Seed interaction edges (static, no learning) | `interaction_graph` |
| **Provenance** | `estimator_version`, `hypothesis_id` | metadata |

### What the review should establish

| Sub-question | Method |
|--------------|--------|
| Which fields do reviewers **notice** without prompting? | T1, T3 — post-task recall |
| Which fields do reviewers **cite** when explaining the day? | T2, T7 |
| Is **regime** more salient than six phases? | Compare recall rates |
| Does **dissent** change the story reviewers tell? | T3 on E8 (fear vs uptrend) |

### Working hypothesis (to test, not assert)

Snapshots provide a **structured multi-angle headline** — credit, macro, sentiment, activity, integration, price — plus **explicit disagreement** (L5). That is unique vs single-indicator dashboards. Whether it is **sufficient** is unknown.

---

## Question 2: What information is redundant?

### Candidates from validation (pre-review)

| Redundancy | Evidence | Human impact to test |
|------------|----------|----------------------|
| **L2 vs L4 activity** | INDPRO shared; κ low but \|ρ\| 0.42 (2E) | Do reviewers treat L4 as duplicate of L2? |
| **Regime vs L1+L2** | Regime is deterministic from L1+L2 | Is regime additive or repetitive? |
| **L5 `redundant` vs aligned L2–L4** | Redundancy flags when same polarity | Do reviewers ignore L5 when phases already visible? |
| **Seed graph edges** | Static, no learned weights | T1: do reviewers read graph section? (expect: ignore) |
| **Confidence scores** | Often similar across layers | Do reviewers use confidence or only phase? |
| **Full `report latest` vs `explain`** | Explain is subset narrative | T3: measure overlap perception |

### Review method

- After T1, ask: *"Which layers told you the same thing?"*
- Track **time-on-section** if screen recording available
- Map redundant pairs to 2E overlap table — no new metrics

### Success criterion for redundancy finding

Document **≥3 fields** reviewers consistently skip or duplicate — becomes reporting deprioritization list (not layer removal).

---

## Question 3: What information is missing?

### Candidates from validation and null results

| Gap | Source | Review question |
|-----|--------|-----------------|
| **Intensity within phase** | Coarse 3–5 bins; P3 nulls | "How stressed is credit *within* late_cycle?" |
| **Change velocity** | Phases sticky; monthly fill | "Is macro getting worse or stable?" |
| **Release calendar** | Staleness hours opaque to some users | "When does L2 next update?" |
| **Historical context** | Single-date explain | "How unusual is today vs last year?" |
| **Cross-episode pattern** | E1–E8 static | "How does today compare to 2011?" |
| **Liquidity / funding specifics** | L1 rules summary only | "What's driving L1 today?" (inputs help partially) |
| **Geographic / sector split** | Not in Stage 1 | Out of scope — note if requested |
| **Explicit uncertainty prose** | Confidence numeric only | "How sure should I be?" |

### Review method

- T7 open-ended — code responses into gap taxonomy
- Ask after E5 (COVID): *"What surprised you that wasn't in the snapshot?"*

### Distinguish missing vs unnecessary

| Type | Action |
|------|--------|
| **Missing and needed** | Stabilization doc/report backlog (no layer change) |
| **Missing but out of mission** | Record as Stage 2 or declined |
| **Missing but redundant with external tools** | Document "use FRED for X" |

---

## Question 4: Which report outputs are actually helpful?

### Output inventory

| Command | Primary audience | Hypothesis |
|---------|------------------|------------|
| `report explain` | **Humans** | Highest usefulness — plain narrative |
| `report staleness` | Risk reviewers | High when L2–L4 very_stale |
| `report episode` | Crisis replay | High for historical dates |
| `report latest` | Maintainers / debug | Low for humans — too dense |
| `report health` | Operators | High for ops, zero for market understanding |
| `report range` | Researchers | Medium — distribution context |
| `report episodes` | Onboarding | Medium — catalog only |
| `snapshot latest` | Quick check | Low — superseded by explain |

### Review mapping

| Task | Outputs tested |
|------|----------------|
| T1 | explain vs latest |
| T3 | explain vs latest (E8) |
| T4 | staleness + explain |
| T5 | range |
| T6 | episode vs markdown |

### Helpfulness threshold

**Helpful** = median score ≥ +1 across primary cohort for that output.

---

## Question 5: Which outputs are ignored?

### Expected ignored (hypothesis)

| Output | Why |
|--------|-----|
| Seed **interaction graph** edges | No learned weights; not actionable |
| **estimator_version** / hypothesis_id | Maintainer metadata |
| L5 **redundancy_flags** detail | Jargon without training |
| **report range** phase counts | Too aggregate without narrative |
| `umsm status` | Ops, not market |

### Review method

- Post-T1: *"What did you skip?"*
- Track whether graph section cited in any task (expect 0)
- Compare `report latest` line count read vs `explain` (self-report)

### Action if confirmed ignored

- Collapse or move to `report latest --verbose` (future — **not in this plan**)
- User guide: lead with explain, demote graph to appendix

---

## Question 6: How should episode comparisons be improved?

### Current state

| Asset | Limitation |
|-------|------------|
| `docs/episodes/E01–E08` | Static phases from 2E; no side-by-side |
| `report episode E1` | Single date explain only |
| 2E ratings | Plausible/Mixed — not shown in CLI |

### Gaps for human comparison

1. **No multi-date panel** — cannot see Lehman week evolution (2008-09-15 vs 10-10)
2. **No cross-episode table** — "today vs 2011 vs 2020"
3. **No window summary** — ±30d phase transitions absent
4. **Stale vs live confusion** — episode doc vs DB may diverge if rebuilt
5. **No "what changed"** — day-over-day dissent/regime flip invisible in episode view

### Proposed improvements (documentation / reporting only — future execution)

| ID | Improvement | Type |
|----|-------------|------|
| **EC1** | Episode **anchor panel** — all anchors for one episode in one table | Doc template |
| **EC2** | **Cross-episode matrix** — rows=episodes, cols=L1–L6 at primary date | Doc |
| **EC3** | `report episode E1 --compare E7` | CLI spec (post-review) |
| **EC4** | **Window digest** — regime + L5 phase counts over ±N days | CLI spec |
| **EC5** | Link episode page ↔ `explain-date` output explicitly | Doc |
| **EC6** | **User narrative prompt**: "Compare credit cycle now to E7 SVB" | Review task T8 (add) |

### Review task (proposed T8)

Give reviewers E8 explain + E3 markdown side-by-side. Ask: *"What framework would make comparing these easiest?"* Code responses into EC1–EC6 priority.

---

## Question 7: Does UMSM increase understanding of market conditions?

### This is the capstone question

Cannot be answered by builders alone. Requires usage review synthesis.

### Dimensions of "understanding"

| Dimension | Measure | Pass indicator |
|-----------|---------|----------------|
| **Comprehension** | Post-task quiz (regime, dissent, staleness) | ≥80% correct primary cohort |
| **Calibration** | Reviewer rates confidence vs stated UMSM confidence | Not overconfident on stale L2 |
| **Narrative coherence** | Blind rating of explain prose vs human-written stub | UMSM ≥ stub on clarity |
| **Crisis recognition** | T2 Lehman — does snapshot match known history? | ≥+1 rubric |
| **Synthesis** | T7 — can reviewer explain without UMSM open? | Yes for ≥2/3 primary |
| **Trust** | Would use before external news? | ≥2/3 primary say yes with staleness caveats |

### Pre-review evidence (does not substitute for human review)

| For | Against |
|-----|---------|
| 2E G3: episodes Plausible/Mixed | P3: no forward skill |
| E8: fear vs uptrend visible in L5 | Coarse phases hide intensity |
| Staleness policy now explicit | Monthly layers often very_stale |
| Explain narrative exists | L2/L4 overlap may confuse |
| 8/8 episode snapshots present | COVID shows macro lag (E5) |

### Verdict framework (for USAGE_REVIEW_REPORT)

| Verdict | Conditions |
|---------|------------|
| **USEFUL** | Median understanding score ≥ +1; comprehension pass; trust ≥2/3 |
| **USEFUL WITH CAVEATS** | Helpful for crises and splits; not for daily macro precision |
| **NOT USEFUL** | Median ≤ 0; reviewers prefer raw inputs; trust <1/3 |
| **INCONCLUSIVE** | n too small or high variance |

**Usage usefulness is independent of forecast skill.** UMSM can be **USEFUL WITH CAVEATS** while P3 remains null.

---

## Work packages

| WP | Task | Output |
|----|------|--------|
| **U0** | Approve this plan | Signed plan |
| **U1** | Recruit reviewers (3+2) | Roster |
| **U2** | Prepare task booklet + rubric | `docs/usage_review/TASK_BOOKLET.md` |
| **U3** | Run sessions (CLI only) | Raw rubrics |
| **U4** | Synthesize | `docs/USAGE_REVIEW_REPORT.md` |
| **U5** | Update USER_GUIDE + episode docs from findings | Doc patches only |
| **U6** | Stabilization backlog reprioritization | `STABILIZATION_STATUS.md` update |

**No layer changes.** Reporting/doc changes only after U5, gated on U4.

---

## Timeline (suggested)

| Week | Activity |
|------|----------|
| 1 | U0–U2: approve plan, recruit, booklet |
| 2 | U3: run reviews |
| 3 | U4–U5: report + doc updates |
| 4 | U6: backlog; mission lock check-in |

---

## Risks

| Risk | Mitigation |
|------|------------|
| Builders review their own work | Require external cohort |
| Conflating usefulness with alpha | Explicit mission-lock briefing |
| Small n | Report INCONCLUSIVE honestly |
| Review drives layer tuning pressure | Mission lock D3 — findings → docs only |
| Episode docs stale vs DB | T6 compares both; note divergence |

---

## Success of this plan

The plan succeeds when `docs/USAGE_REVIEW_REPORT.md` answers all seven questions with **evidence from human tasks** — not builder opinion — and produces a prioritized list of **reporting and documentation** improvements only.

---

## References

- `docs/UMSM_MISSION_LOCK.md`
- `docs/USER_GUIDE.md`
- `docs/STALENESS_POLICY.md`
- `docs/PHASE_2E_E2_CRISIS_REPORT.md`
- `docs/PHASE_3_NULL_RESULTS_REVIEW.md`
- `docs/episodes/README.md`
- `docs/validation_artifacts/stabilization/snapshot_quality.json`
