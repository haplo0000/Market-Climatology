# Market Climatology Rename Plan

**Status:** Planning only — no implementation  
**Goal:** Officially reframe **UMSM** as a **Market Climatology** platform while preserving existing architecture, code behavior, validation history, and mission lock  
**Authority:** `docs/UMSM_MISSION_LOCK.md` (content updated; filename retained in v1)  
**Out of scope:** Logic changes, schema changes, layer rule changes, `mve/` edits, re-running validation, forecasting/trading language

**Deliverable after execution (not now):** Wording pass across README, UI, and docs; updated smoke tests; `docs/MARKET_CLIMATOLOGY_RENAME_REPORT.md` (short changelog of strings only)

---

## Executive summary

**Market Climatology** becomes the **official product name** for what UMSM builds: honest, daily description of market **conditions** and their **historical footprint** — like climate science describing regimes and recurrence, **not** like a weather forecast for tomorrow's trade.

**UMSM** (Unified Market System Model) remains the **engine name**: Python package `umsm`, CLI `python -m umsm`, database `umsm.sqlite`, env `UMSM_DB_PATH`. No package rename in v1.

```
Public framing          Implementation (unchanged)
─────────────────────   ───────────────────────────
Market Climatology  →   umsm/ package + SQLite corpus
Daily Market Climate Brief → ui/ read-only dashboard
Market Climate Atlas  →   umsm.atlas.* (Atlas)
SystemSnapshot      →   system_snapshots table + composer
market state (noun) →   atomic daily observation (keep term)
```

**One-sentence tagline (recommended):**

> **Market Climatology — daily conditions, historical context, no forecast.**

**Expanded tagline (README / UI subtitle):**

> **UMSM Market Climatology** — honest daily **SystemSnapshot** of six subsystem layers, plus regime, staleness, and dissent. Historical context only; not a forecast, not trading advice, no alpha claims.

---

## Canonical terminology map

| Current (user-facing) | New (user-facing) | Keep / change | Notes |
|----------------------|-------------------|---------------|-------|
| market-state intelligence | **Market Climatology** | Replace in prose | Primary product label |
| Market-state intelligence | **Market Climatology** | Replace (title case) | Headers, mission |
| market state (noun) | **market state** | **Keep** | Atomic observation on a date |
| market-state (adjective) | **market-state** or **market climate** | Keep where technical | e.g. "market-state description" OK in Atlas docs |
| SystemSnapshot | **SystemSnapshot** | **Keep** | Type/table name |
| UMSM | **UMSM** | **Keep** | Subtitle: "the Market Climatology platform" |
| Unified Market System Model | **Unified Market System Model (UMSM)** | **Keep** | First mention pairs with Market Climatology |
| Atlas | **Atlas** or **Market Climate Atlas** | Display optional | CLI/code: `atlas`; prose may use long form once |
| Market State Atlas | **Market Climate Atlas** | Display/docs | File names may stay `PHASE_4_MARKET_STATE_ATLAS_PLAN.md` |
| Daily Market Brief | **Daily Market Climate Brief** | Replace (UI) | Page title / h1 |
| Today's Market Story | **Today's Market Climate** (optional) | Optional UI | Hero section; keep if "story" reads better |
| retrospective intelligence | **historical context** / **climatology** | Prefer in new copy | Avoid implying prediction |
| weather analogy (README) | **climatology analogy** | Reframe | Tie to official name; keep "not a forecast" |

### Forbidden renames (internals)

| Identifier | Action |
|------------|--------|
| `umsm/` package | **Do not rename** |
| `UMSM_DB_PATH`, `umsm.sqlite`, `umsm.yaml` | **Do not rename** |
| `system_snapshots`, `layer_states` | **Do not rename** |
| `L1`–`L6`, regime codes, phase enums | **Do not rename** (display labels already humanized in UI) |
| `mve/` | **Do not touch** |
| Validation JSON artifacts | **Do not edit** |
| Git history / commit messages | **Do not rewrite** |

---

## Exact wording recommendations

### Mission statement (replaces opening quote in `UMSM_MISSION_LOCK.md`)

> **UMSM exists to produce honest, explainable, daily Market Climatology — a structured snapshot of how money, macro, psychology, activity, cross-layer structure, and price each read at a point in time — for research and risk awareness. Market Climatology describes conditions and historical context; it does not predict outcomes. UMSM does not exist to generate forecasts, trading signals, or alpha unless and until pre-registered skill tests prove otherwise.**

Add immediately below:

> **Climatology, not forecast:** Like climate science summarizes regimes and recurrence, UMSM summarizes market **states** and **historical analogs**. It is not a weather forecast for prices.

### README title block

```markdown
# Market Climatology (UMSM)

**Unified Market System Model** — the Market Climatology platform  
**Status:** Stabilization Phase — Market Climatology (forecasting **paused**)  
**Mission lock:** `docs/UMSM_MISSION_LOCK.md`  
**User guide:** `docs/USER_GUIDE.md`
```

### README "What This Is" (replace §What This Is opening)

```markdown
UMSM is the **Market Climatology** platform: daily **SystemSnapshot** of six subsystem views (money/credit, macro, psychology, activity, cross-layer structure, price), plus regime, staleness, and dissent.

Market Climatology answers: *What conditions read today? How do they compare to history?* It does **not** answer: *What will happen next? Should I trade?*
```

### UI header (`ui/templates/dashboard.html`)

| Element | New text |
|---------|----------|
| `<h1>` | `Daily Market Climate Brief` |
| `.subtitle` | `Generated by UMSM Market Climatology — historical context only.` |
| `.mission-lock` | `Not a forecast · Not trading advice · No alpha claims` *(unchanged)* |

### UI footer (`ui/schemas/dashboard.py` → `footer_disclaimer`)

```
Historical context only. Not a forecast. Not trading advice.
Market Climatology only — no alpha claims.
```

### FastAPI metadata (`ui/app.py`)

| Field | New text |
|-------|----------|
| `title` | `Daily Market Climate Brief` |
| `description` | `Market Climatology only. Not a forecast. Not trading advice.` |

### CLI root (`umsm/cli/main.py`)

```python
description="UMSM — Market Climatology platform (Stabilization; forecasting paused)"
```

### CLI atlas subcommand help

```python
help="Market Climate Atlas — retrospective analog search (historical context only)"
```

### Atlas CLI banners (display strings only)

| File | Current | New |
|------|---------|-----|
| `umsm/atlas/core.py` | `UMSM Market State Atlas (A0) - retrospective analog search` | `UMSM Market Climate Atlas (A0) — retrospective analog search` |
| `umsm/atlas/explain.py` | `UMSM Market State Atlas (A1/A2/A3) - analog match explanation` | `UMSM Market Climate Atlas (A1) — analog match explanation` |
| `umsm/atlas/rarity.py` | `... (A2) - state frequency and rarity` | `UMSM Market Climate Atlas (A2) — state frequency and rarity` |
| `umsm/atlas/timeline.py` | `... (A3) - state timeline` | `UMSM Market Climate Atlas (A3) — state timeline` |
| `umsm/atlas/narrative.py` | `... (A4) - market-state narrative` | `UMSM Market Climate Atlas (A4) — market climate narrative` |

*Note: em dashes in CLI output; ASCII hyphen acceptable on Windows (existing convention).*

### Atlas module docstrings (display-adjacent, low risk)

| File | New first line |
|------|----------------|
| `umsm/atlas/__init__.py` | `"""Market Climate Atlas — retrospective snapshot similarity (Phase 4)."""` |
| `umsm/cli/atlas.py` | `"""CLI handlers for Market Climate Atlas."""` |
| `umsm/atlas/narrative.py` | `"""Atlas A4 — rule-based market climate narrative (retrospective only)."""` |

### `presentation.py` narrative strip guard

Update prefix check from `Market-state intelligence` to `Market Climatology` if narrative footer text changes.

---

## File-by-file change list

### Tier 0 — Canonical (do first)

| File | Change type | Specific edits |
|------|-------------|----------------|
| `docs/MARKET_CLIMATOLOGY_RENAME_PLAN.md` | **This file** | Plan only |
| `docs/UMSM_MISSION_LOCK.md` | Mission prose | New mission quote (above); add "Climatology, not forecast" box; replace "market-state intelligence" → "Market Climatology" in tables §A–E where product name; **keep filename**; add header: `# Market Climatology Mission Lock (UMSM)` |
| `README.md` | Title, tagline, What This Is | Full block replacements above; add Market Climatology callout before Weather Analogy; retitle §Weather Analogy → **Climatology analogy (architectural only)** with sentence: *Official product framing is Market Climatology; weather remains an analogy only.* |

### Tier 1 — Operator-facing docs

| File | Edits |
|------|-------|
| `docs/USER_GUIDE.md` | Title: `# UMSM User Guide — Market Climatology`; Web section: "Daily Market Climate Brief"; replace "market-state intelligence" in prose; add climatology disclaimer under Web dashboard |
| `docs/DEPLOYABLE_INTERFACE_PLAN.md` | Title suffix; Goal line: "deployable daily-use interface for **Market Climatology**"; executive summary first sentence; requirement map labels; trust banner / footer examples use new footer string |
| `docs/STABILIZATION_PLAN.md` | Goal: "best **Market Climatology** platform possible" |
| `docs/STABILIZATION_STATUS.md` | One-line scope note at top: "UMSM stabilization — Market Climatology platform" |
| `docs/USAGE_REVIEW_PLAN.md` | Goal line only |
| `docs/USAGE_REVIEW_REPORT.md` | Opening verdict: "Market Climatology" where product name; keep all date findings **unchanged** |
| `docs/ARCHITECTURE.md` | §1.1 add footnote: product name Market Climatology; do not rewrite validation claims |

### Tier 2 — Atlas & Phase 4 docs

| File | Edits |
|------|-------|
| `docs/PHASE_4_MARKET_STATE_ATLAS_PLAN.md` | Title: `# Phase 4 Plan — Market Climate Atlas`; Mission line; executive summary "retrospective **climatology**" once; **keep filename** |
| `docs/ATLAS_A0_REPORT.md` | Title: `Market Climate Atlas (A0)`; summary "market-state description" → keep or "market state description" |
| `docs/ATLAS_A2_REPORT.md` | Same title pattern |
| `docs/ATLAS_A3_REPORT.md` | Same |
| `docs/ATLAS_A4_REPORT.md` | Same |
| `docs/ATLAS_A3_TIMELINE_PLAN.md` | Mission + CLI sketch banner string |
| `docs/ATLAS_A4_NARRATIVE_PLAN.md` | Mission references |
| `docs/ATLAS_A5_HISTORICAL_AFTERMATH_PLAN.md` | "Daily Market Brief" → "Daily Market Climate Brief"; footer disclaimer string |
| `docs/ATLAS_A0_REPORT.md` … `A4` | Header only + one product sentence; **do not alter test counts, dates, or validation tables** |

### Tier 3 — UI (display only)

| File | Edits |
|------|-------|
| `ui/templates/dashboard.html` | h1, subtitle (see above) |
| `ui/templates/error.html` | Link: `Return to Daily Market Climate Brief` |
| `ui/templates/partials/footer.html` | No template change if `vm.footer_disclaimer` updated in schema |
| `ui/schemas/dashboard.py` | `footer_disclaimer` string |
| `ui/app.py` | FastAPI `title`, `description` |
| `ui/routes/dashboard.py` | HTML `<title>`: `Daily Market Climate Brief — {date}` |
| `ui/services/presentation.py` | `format_narrative_brief` skip prefix if narrative adds climatology footer |
| `Dockerfile.ui` | Comment header: "UMSM Market Climatology — read-only UI" |
| `docker-compose.ui.yml` | Comment only |

### Tier 4 — CLI display strings (no logic)

| File | Edits |
|------|-------|
| `umsm/cli/main.py` | Root description; atlas help string |
| `umsm/atlas/core.py` | Banner line ~285 |
| `umsm/atlas/explain.py` | Banner line ~263 |
| `umsm/atlas/rarity.py` | Banner line ~193 |
| `umsm/atlas/timeline.py` | Banner line ~477 |
| `umsm/atlas/narrative.py` | Banner line ~252; module docstring |
| `umsm/atlas/__init__.py` | Module docstring |
| `umsm/cli/atlas.py` | Module docstring |

### Tier 5 — Tests (string assertions only)

| File | Edits |
|------|-------|
| `tests/test_ui_dashboard.py` | Assert `Daily Market Climate Brief`, `Market Climatology`, updated footer fragment |

### Tier 6 — Optional / defer (link hygiene pass)

| File | Action |
|------|--------|
| `docs/PHASE_2E_*.md`, `docs/P3_*.md` | **No content change** unless accidental "market-state intelligence" in summary — grep pass only |
| `docs/episodes/README.md` | Optional one-line: "Episode library for UMSM Market Climatology" |
| `docs/RESEARCH_ROADMAP.md` | Optional forward-looking docs — add banner "historical name UMSM; product: Market Climatology" |
| `coordination/*` | If added later, use new name |

### Files explicitly NOT in scope

| Path | Reason |
|------|--------|
| `umsm/layers/*`, `umsm/snapshot/composer.py` | Logic |
| `umsm/db/migrations/*` | Schema |
| `data/*`, `config/umsm.yaml` | Paths / config names |
| `mve/**` | User rule |
| `docs/validation_artifacts/**` | Immutable results |
| `tests/test_atlas_*.py` | No banner assertions today; run full suite after CLI string change only if snapshots added |

---

## What NOT to change

| Category | Rule |
|----------|------|
| **Code logic** | No changes to similarity, layers, ingest, snapshot composition, Atlas algorithms |
| **Database** | No table/column renames; `system_snapshots` stays |
| **Package/module paths** | `umsm`, `ui`, `import umsm` unchanged |
| **Env vars & artifacts** | `UMSM_DB_PATH`, `umsm.sqlite`, `requirements-umsm.txt` unchanged |
| **Layer identifiers** | `L1`–`L6` in code and DB; UI display names already human-readable |
| **Validation history** | Phase 2E, P3, stabilization JSON — no retroactive edits |
| **`mve/`** | No edits |
| **Forecasting/trading copy** | Do not add new forecast paths; keep "paused" language |
| **Mission lock constraints** | All prohibitions (no alpha, no trading bot) remain |
| **Git history** | No filter-branch |

---

## Risks

| Risk | Severity | Mitigation |
|------|----------|------------|
| **Cosmetic rename hides weak evidence** | High | Rename is **labeling only**; mission lock and null-result docs stay prominent; README keeps "Honest answer: unknown" sections |
| **"Climatology" read as prediction** | Critical | Fixed subtitle: *Climatology, not forecast*; every UI footer unchanged in substance; ban "climate outlook", "forecast", "expected move" in new copy |
| **Confusion with meteorology** | Medium | One README paragraph: analogy only; product is financial market **conditions** |
| **Over-renaming internals** | High | Terminology map §Forbidden renames; code review gate: only Tier 3–4 string diffs |
| **Broken doc links** | Medium | Keep `UMSM_MISSION_LOCK.md` filename; grep `market-state intelligence` after pass; optional redirect note at top of mission lock |
| **Test drift** | Low | Update `test_ui_dashboard.py` in same PR as UI |
| **Split branding** (UMSM vs Market Climatology) | Medium | Standard first mention: "**Market Climatology (UMSM)**" |
| **Atlas "Climate" implies forward path** | Medium | Atlas reports keep "retrospective only" lead; A5 aftermath labels unchanged |
| **Stakeholder expects new capabilities** | Medium | Rename PR description states explicitly: **zero feature delta** |

---

## Recommended implementation order

### Phase R0 — Spec lock (½ day)

1. Approve this plan and canonical terminology map  
2. Approve exact mission quote and UI strings  
3. Grep baseline: `rg -i "market-state intelligence|Daily Market Brief|Market State Atlas" ` → save count for rename report  

### Phase R1 — Canonical docs (½ day)

1. `docs/UMSM_MISSION_LOCK.md` — mission quote + climatology box  
2. `README.md` — title, What This Is, climatology analogy note  
3. `docs/USER_GUIDE.md` — title + web section  

### Phase R2 — UI strings (½ day)

1. `ui/schemas/dashboard.py` footer  
2. `ui/templates/dashboard.html`, `error.html`  
3. `ui/app.py`, `ui/routes/dashboard.py`  
4. `ui/services/presentation.py` strip guard  
5. `tests/test_ui_dashboard.py`  
6. Run: `pytest tests/test_ui_dashboard.py`  

### Phase R3 — CLI display banners (½ day)

1. `umsm/cli/main.py`  
2. `umsm/atlas/*.py` banner lines + docstrings  
3. Smoke: `python -m umsm atlas nearest` (visual check)  
4. Run: `pytest tests/test_atlas_a0.py … test_atlas_a4.py` (regression)  

### Phase R4 — Secondary docs (1 day)

1. `STABILIZATION_PLAN.md`, `STABILIZATION_STATUS.md`  
2. `DEPLOYABLE_INTERFACE_PLAN.md`  
3. `PHASE_4_MARKET_STATE_ATLAS_PLAN.md`  
4. Atlas reports A0–A4 and plans A3–A5  
5. `USAGE_REVIEW_*.md` (product name only)  

### Phase R5 — Verification (½ day)

1. Grep residual `market-state intelligence` — triage: replace vs intentional technical use  
2. Link check: `UMSM_MISSION_LOCK.md`, `USER_GUIDE.md` from README  
3. Write `docs/MARKET_CLIMATOLOGY_RENAME_REPORT.md`: files touched, string pairs, grep before/after counts  
4. Manual UI: confirm disclaimers visible at http://127.0.0.1:8000/  

### Phase R6 — Deferred (optional)

- Rename `UMSM_MISSION_LOCK.md` → `MARKET_CLIMATOLOGY_MISSION_LOCK.md` with stub redirect (only if link sweep is complete)  
- `docs/ARCHITECTURE.md` deeper reframing  
- UI hero: `Today's Market Story` → `Today's Market Climate`  
- GitHub repo description / remote README badge  

---

## Acceptance checklist

| # | Criterion |
|---|-----------|
| R-G1 | README title is **Market Climatology (UMSM)** |
| R-G2 | Mission lock quote uses **Market Climatology** and **Climatology, not forecast** box |
| R-G3 | UI h1 is **Daily Market Climate Brief**; footer contains **Market Climatology only — no alpha claims** |
| R-G4 | No changes under `umsm/layers/`, `umsm/snapshot/composer.py`, `mve/` |
| R-G5 | `pytest tests/` passes (at minimum UI + atlas tests) |
| R-G6 | Validation artifact files byte-identical before/after |
| R-G7 | Zero new forecast/trading/alpha promises in added text |

---

## Quick reference — string substitution cheat sheet

| Find (user-facing) | Replace with |
|--------------------|--------------|
| `market-state intelligence` | `Market Climatology` |
| `Market-state intelligence` | `Market Climatology` |
| `Market-State Intelligence` | `Market Climatology` |
| `Daily Market Brief` | `Daily Market Climate Brief` |
| `Market State Atlas` | `Market Climate Atlas` |
| `market-state narrative` | `market climate narrative` |
| `Market-state intelligence only` | `Market Climatology only` |

**Do not replace** when referring to the technical noun **market state** on a date (e.g. "similar market-state description" in Atlas A0 report body is acceptable; optional soften to "similar market state description").

---

## References

- `docs/UMSM_MISSION_LOCK.md`
- `docs/STABILIZATION_PLAN.md`
- `docs/DEPLOYABLE_INTERFACE_PLAN.md`
- `docs/PHASE_4_MARKET_STATE_ATLAS_PLAN.md`
- `docs/USAGE_REVIEW_REPORT.md`
- `README.md` § Weather Analogy (to be reframed)

---

*Planning document only. No implementation until explicitly approved.*
