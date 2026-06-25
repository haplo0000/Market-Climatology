# Deployable Interface Plan — UMSM v1.0

**Status:** Planning only — no implementation  
**Goal:** Design a **deployable daily-use interface** for market-state intelligence  
**Mission:** `docs/UMSM_MISSION_LOCK.md` — describe, do not predict  
**Inputs:** Existing SQLite DB (`data/umsm.sqlite`), UMSM + Atlas Python packages (read-only consumption)

**Out of scope:** Forecasts, trading, alpha, layer/`mve/` changes, cloud-only architecture, authentication (v1), rewriting core logic.

**Deliverable after execution (not now):** `ui/` package + `Dockerfile` + deploy manifest + `docs/UI_DEPLOYMENT_REPORT.md`

---

## Executive summary

UMSM today is **CLI-complete** but **operator-friction heavy** (4+ commands per session; usage review: narrative-first, trust banner missing). v1.0 UI should be a **single-screen daily dashboard** backed by a **thin FastAPI layer** that calls existing `umsm.*` and `umsm.atlas.*` functions — never reimplements estimators.

**Recommended path:** FastAPI + Jinja2 server-rendered dashboard (see §9). Streamlit is a valid **48-hour prototype** only.

```
Browser  →  FastAPI (ui/)  →  umsm.snapshot / umsm.atlas / umsm.snapshot.report
                ↓
         data/umsm.sqlite (read-only)
```

---

## Interface requirements map

| # | Requirement | Primary source (existing code) | UI region |
|---|-------------|------------------------------|-----------|
| 1 | Today's SystemSnapshot | `fetch_snapshot()`, `format_snapshot_summary()` | Header card |
| 2 | Six-layer state panel | `layer_states` from snapshot JSON | Layer grid (L1–L6) |
| 3 | L5 coherence / dissent | L5 `state_data`, `dissent_map` | L5 detail strip |
| 4 | Atlas narrative | `compose_narrative()` / `run_atlas_narrative()` | Narrative panel (hero) |
| 5 | Rarity | `StateFrequencyIndex.report_for()` | Rarity chips |
| 6 | Timeline summary | `build_timeline_report()` compact fields | Timeline card |
| 7 | Top historical analogs | `find_nearest(k=3)` + `explain_analog()` | Analog table |
| 8 | Staleness / trust banner | `staleness_map`, usage-review heuristics | Top banner (conditional) |
| 9 | Episode overlap | `timeline.episode_overlaps`, `resolve_episode()` | Episode card |
| 10 | Investigation prompts | Rule-based links/questions | Sidebar / footer |

---

## 1. Best interface stack (fastest **stable** deployment)

### Options compared

| Stack | Time to MVP | Stability | Layout control | API reuse | Deploy to Render/Railway/Fly |
|-------|-------------|-----------|----------------|-----------|------------------------------|
| **FastAPI + Jinja2** | Medium (3–5 days) | **High** | **High** | **Yes** | **Excellent** |
| **Streamlit** | Fast (1–2 days) | Medium | Low | No | Good (streamlit run) |
| **FastAPI + React** | Slow (2+ weeks) | High | High | Yes | Excellent |
| **Static HTML + subprocess CLI** | Fast | **Low** | Medium | No | Poor |

### Recommendation: **FastAPI + Jinja2 (server-rendered)**

**Why not Streamlit for v1.0 stable:**

- Ten distinct panels + trust banner + date picker → fighting Streamlit layout.
- Full script rerun on interaction; harder to cache Atlas index per request.
- Usage review wants **narrative hero + conditional banner** — easier in templates.
- FastAPI gives **JSON endpoints for free** (mobile, scripts, future SPA) without second implementation.

**Why not React yet:**

- v1.0 mission is **daily readability**, not frontend product. Server-rendered ships faster with fewer moving parts.

**Dependencies to add (implementation phase only):**

```
fastapi>=0.110
uvicorn[standard]>=0.27
jinja2>=3.1
```

Keep `requirements-umsm.txt` separate; add `requirements-ui.txt` or optional extra `[ui]` in pyproject when implemented.

---

## 2. Folder structure

```
Market-Model/
├── umsm/                    # unchanged core
├── ui/
│   ├── __init__.py
│   ├── main.py              # FastAPI app factory, lifespan
│   ├── config.py            # UMSM_DB_PATH env override
│   ├── routes/
│   │   ├── __init__.py
│   │   ├── dashboard.py     # GET /  , GET /date/{d}
│   │   └── api.py           # GET /api/v1/... JSON
│   ├── services/
│   │   ├── __init__.py
│   │   ├── snapshot.py      # wrap fetch_snapshot, parse layers
│   │   ├── atlas.py         # wrap narrative, rarity, timeline, nearest
│   │   ├── trust.py         # trust banner rules (usage review)
│   │   └── prompts.py       # investigation prompt generator
│   ├── schemas/
│   │   └── dashboard.py     # Pydantic view models (optional)
│   ├── templates/
│   │   ├── base.html
│   │   ├── dashboard.html
│   │   └── partials/
│   │       ├── trust_banner.html
│   │       ├── layer_panel.html
│   │       ├── narrative.html
│   │       ├── rarity.html
│   │       ├── timeline.html
│   │       ├── analogs.html
│   │       ├── episodes.html
│   │       └── prompts.html
│   └── static/
│       ├── style.css
│       └── app.js           # date picker, minimal UX
├── Dockerfile               # implementation phase
├── docker-compose.yml       # optional: ui + volume mount data/
└── docs/
    └── DEPLOYABLE_INTERFACE_PLAN.md   # this file
```

**Rules:**

- `ui/services/*` may **only import** from `umsm.*` — no SQL except via `umsm.db.connection`.
- No duplicate Atlas math in `ui/`.

---

## 3. Pages and components

### v1.0 pages (minimum)

| Page | Route | Purpose |
|------|-------|---------|
| **Daily dashboard** | `GET /` | Latest snapshot — default landing |
| **Historical date** | `GET /date/{yyyy-mm-dd}` | Same layout for any corpus date |
| **Health (optional)** | `GET /health` | DB reachable, latest snapshot date |

No login page in v1.0.

### Single-page layout (top → bottom)

```
┌─────────────────────────────────────────────────────────────┐
│ TRUST BANNER (conditional, sticky)                          │
├─────────────────────────────────────────────────────────────┤
│ Header: date picker | latest date | regime | snapshot id    │
├──────────────────────────┬──────────────────────────────────┤
│ SIX-LAYER PANEL (2×3)    │ L5 coherence + dissent pairs     │
│ L1 L2 L3                 │                                  │
│ L4 L5 L6                 │                                  │
├──────────────────────────┴──────────────────────────────────┤
│ ATLAS NARRATIVE (A4 — primary reading column)               │
├──────────────────────────┬──────────────────────────────────┤
│ RARITY + TIMELINE SUMMARY│ EPISODE OVERLAP                  │
├──────────────────────────┴──────────────────────────────────┤
│ TOP 3 ANALOGS (date, similarity, one-liner)                 │
├─────────────────────────────────────────────────────────────┤
│ INVESTIGATION PROMPTS (bullet list + deep links)            │
├─────────────────────────────────────────────────────────────┤
│ Footer: mission disclaimer (no forecast / not trading)    │
└─────────────────────────────────────────────────────────────┘
```

### Component data contracts (view models)

| Component | Fields |
|-----------|--------|
| **Header** | `snapshot_date`, `regime`, `regime_confidence`, `latest_available_date` |
| **Layer panel** | per layer: `code`, `phase`, `confidence`, `staleness_band`, `active` |
| **L5 strip** | `phase`, `coherence`, `coherence_bucket`, `dissent_pairs[]`, `pair_count` |
| **Narrative** | `sections A–D` as markdown or preformatted text blocks |
| **Rarity** | `count`, `corpus_total`, `frequency_pct`, `classification`, `percentile` |
| **Timeline** | `first`, `last`, `peak_year`, `decade_pattern`, `rarity_drift`, `longest_absence` |
| **Analogs** | `[{date, similarity, one_liner}]` max 3 |
| **Episodes** | `[{id, name, days, overlap_pct}]` top 3 nonzero; `verdict` |
| **Trust banner** | `level` (ok / caution / alert), `messages[]` |
| **Prompts** | `[{label, href, reason}]` |

---

## 4. API endpoints (if needed)

HTML dashboard is primary; JSON API supports scripts and future clients.

### HTML routes

| Method | Path | Handler |
|--------|------|---------|
| GET | `/` | Dashboard (latest) |
| GET | `/date/{snapshot_date}` | Dashboard (historical) |
| GET | `/health` | `{ "ok": true, "latest": "..." }` |

### JSON API (v1)

| Method | Path | Returns |
|--------|------|---------|
| GET | `/api/v1/snapshot/latest` | Snapshot + layers |
| GET | `/api/v1/snapshot/{date}` | Snapshot or 404 + nearest trading day hint |
| GET | `/api/v1/dashboard/latest` | **Aggregated** view model (all 10 sections) |
| GET | `/api/v1/dashboard/{date}` | Same for date |
| GET | `/api/v1/atlas/narrative/{date}` | Narrative text |
| GET | `/api/v1/atlas/analogs/{date}?k=3` | Top-k analogs |
| GET | `/api/v1/meta/dates` | `{ min, max, latest }` corpus bounds |

**No POST** endpoints in v1.0 (read-only UI). Ingest/build remain CLI/cron.

---

## 5. How to read snapshots and Atlas outputs

### Principle: import, don't shell

```python
# services/atlas.py (conceptual — not implemented yet)
from umsm.config import db_path
from umsm.db.connection import connect
from umsm.snapshot.composer import fetch_snapshot
from umsm.atlas.core import fingerprint_from_snapshot, load_all_fingerprints, find_nearest
from umsm.atlas.rarity import StateFrequencyIndex
from umsm.atlas.timeline import build_timeline_report
from umsm.atlas.narrative import collect_narrative_bundle, compose_narrative
from umsm.atlas.explain import explain_analog
```

### Per-request flow

1. **Resolve date:** `None` → latest; invalid → 404 with `nearest_trading_date` (usage review gap).
2. **Load snapshot:** `fetch_snapshot(conn, date)`.
3. **Fingerprint + index:** `load_all_fingerprints(conn)` once per request (v1); cache in memory with TTL in v1.1.
4. **Bundle:** `collect_narrative_bundle(query, index, corpus)`.
5. **Analogs:** `find_nearest(query, corpus, k=3)` + `explain_analog` per row.
6. **Trust:** `trust.evaluate(snapshot, timeline, rarity)` — rule-based only.

### Caching strategy (v1.1, document now)

| Asset | v1.0 | v1.1 |
|-------|------|------|
| `StateFrequencyIndex` | Build per request (~10k rows, acceptable) | Process-level LRU, invalidate on `snapshot build` |
| Narrative text | Compute per request | Cache keyed by `(date, corpus_mtime)` |
| Static episode docs | Read from `docs/episodes/` on demand | Bake into template at build |

### Environment

| Variable | Default | Purpose |
|----------|---------|---------|
| `UMSM_DB_PATH` | `data/umsm.sqlite` | SQLite location in Docker/cloud |
| `UMSM_CONFIG_ROOT` | repo root | Find `config/` |
| `UMSM_UI_HOST` | `0.0.0.0` | Bind address |
| `UMSM_UI_PORT` | `8080` | HTTP port |

---

## 6. Trust banner rules (usage-review driven)

Display **above fold** when any rule fires:

| Level | Condition | Message (example) |
|-------|-----------|-------------------|
| **alert** | Episode overlap ≥40% **and** L3 ∈ {optimism, euphoria, neutral} on fear-tagged episode | "Sentiment label may lag fast-moving stress this week (monthly macro). Read dissent and episode context." |
| **caution** | `macro_staleness_class == macro_stale` | "Macro layers (L2–L4) may reflect monthly releases forward-filled on the daily calendar." |
| **caution** | Top analog year < query_year − 10 | "Closest structural matches are historical (pre-{year}). Use for shape, not recency." |
| **ok** | None | Banner hidden or subtle "Evidence fresh" for L2–L4 |

No forecast language in any banner.

---

## 7. Investigation prompts (rule-based)

Generated list (3–6 items) with links:

| Trigger | Prompt |
|---------|--------|
| Always | "Read full layer detail" → `report explain-date` equivalent (inline expand or `/api` section) |
| Dissent non-empty | "Which layers oppose?" → scroll to L5 strip |
| Episode overlap >0 | "Open episode {E1}" → static episode markdown or `report episode` text |
| Rarity class ≤ Uncommon | "When did this state first appear?" → timeline card |
| Analog span >20y | "Why are analogs from {decade}?" → timeline + trust note |
| Staleness alert | "Check staleness dashboard" → staleness partial |
| Always | "Compare to prior trading day" → `/date/{prev}` |

Prompts are **questions**, not recommendations to trade.

---

## 8. Deployment path

### Local (developer)

```bash
# Prerequisites: DB built via CLI pipeline
uvicorn ui.main:app --reload --port 8080
# open http://localhost:8080
```

### Docker (recommended for parity)

```dockerfile
# Conceptual — implementation phase
FROM python:3.12-slim
WORKDIR /app
COPY requirements-umsm.txt requirements-ui.txt ./
RUN pip install -r requirements-umsm.txt -r requirements-ui.txt
COPY umsm/ umsm/
COPY ui/ ui/
COPY config/ config/
# data/umsm.sqlite mounted as volume at runtime
ENV UMSM_DB_PATH=/data/umsm.sqlite
CMD ["uvicorn", "ui.main:app", "--host", "0.0.0.0", "--port", "8080"]
```

```yaml
# docker-compose.yml (conceptual)
services:
  umsm-ui:
    build: .
    ports: ["8080:8080"]
    volumes:
      - ./data:/data:ro
```

### Cloud (Render / Railway / Fly.io)

| Platform | Pattern |
|----------|---------|
| **Render** | Web service + persistent disk **or** rebuild DB in cron job, mount read-only |
| **Railway** | Volume plugin for `umsm.sqlite` |
| **Fly.io** | `fly volumes` + single machine |

**Data refresh (outside UI):**

1. Scheduled job (GitHub Actions / cron): `umsm ingest && umsm layers build && umsm snapshot build`
2. UI container **read-only** mounts updated SQLite.

No cloud dependency for core logic — only hosting.

### Authentication

| Context | v1.0 |
|---------|------|
| Localhost | None |
| Team VPN / private network | None |
| Public internet | **Defer** — add HTTP basic auth or OAuth proxy in v1.1 if needed |

---

## 9. Risks

| Risk | Impact | Mitigation |
|------|--------|------------|
| **Stale DB in production** | UI shows old "today" | Display `latest_snapshot_date` prominently; health check warns if >2bd old |
| **Per-request index build slow** | >1s page load | Acceptable v1.0; cache in v1.1 |
| **COVID-style misleading labels** | Trust loss | Trust banner rules (§6) |
| **Weekend date URLs** | 404 frustration | Nearest trading day suggestion |
| **Scope creep to forecasts** | Mission violation | UI copy audit; no chart of returns |
| **Duplicating Atlas logic in UI** | Drift | Import-only rule |
| **Large SQLite on serverless** | Cold start / size limits | Use VM + volume, not scale-to-zero for v1 |
| **Episode markdown not in Docker** | Broken links | `COPY docs/episodes/` into image |

---

## 10. Minimum viable UI (MVP)

**Ship when these exist:**

| Must have | Nice to have (v1.1) |
|-----------|---------------------|
| `GET /` latest dashboard | Date range comparison |
| Date picker → `/date/{d}` | JSON API consumers |
| All 10 sections (can be plain HTML) | Analog diversity filter in UI copy |
| Trust banner (caution + alert rules) | WebSocket auto-refresh |
| Mission footer | Dark mode |
| Mobile-readable CSS (single column) | `report health` page |
| Docker run documented | Auth for public deploy |

**MVP excludes:** ingest UI, layer editing, forecast composer, user accounts, real-time market data.

### MVP acceptance criteria

1. Operator opens `/` and sees **narrative + layers + trust banner** without CLI.
2. Page loads in **<3s** on 10k snapshot corpus (local).
3. Historical date **2008-09-15** renders E1 overlap.
4. **2022-10-15** shows friendly error + **2022-10-14** link.
5. No forbidden words (forecast, buy, sell, alpha) in templates.
6. `docker compose up` works with mounted `data/umsm.sqlite`.

---

## 11. Implementation phases

| Phase | Work | Duration (est.) |
|-------|------|-----------------|
| **UI-0** | Approve this plan | — |
| **UI-1** | `ui/services` wrappers + view models | 1 day |
| **UI-2** | FastAPI routes + Jinja dashboard | 2 days |
| **UI-3** | Trust banner + prompts | 0.5 day |
| **UI-4** | CSS polish + date picker | 0.5 day |
| **UI-5** | Dockerfile + compose + README | 0.5 day |
| **UI-6** | `docs/UI_DEPLOYMENT_REPORT.md` + smoke tests | 0.5 day |

**Total:** ~5 engineering days for MVP.

---

## 12. Recommended implementation path

### Primary: **FastAPI + Jinja2 monolith in `ui/`**

1. Build `DashboardService.get(date)` returning one aggregated view model (calls existing Atlas/report code).
2. Single `dashboard.html` template with partials per section.
3. Add thin JSON API mirroring the same service (no duplicate logic).
4. Dockerize with read-only DB volume.
5. Update `docs/USER_GUIDE.md` with "Daily UI" section pointing to `http://localhost:8080`.

### Alternative (time-boxed spike only): **Streamlit**

Use only if MVP must ship in **<2 days** and layout constraints are acceptable. Plan migration to FastAPI before public deploy.

### Do not

- Rewrite snapshot or Atlas logic in JavaScript.
- Add Redis/Postgres for v1.0.
- Embed TradingView or price forecast charts.
- Block v1.0 on authentication.

---

## Mission compliance

| Rule | Plan |
|------|------|
| Market-state intelligence only | Read-only snapshot + Atlas |
| No forecasts / trading / alpha | Footer + copy audit + no outcome charts |
| No layer / mve changes | UI imports `umsm` only |
| No cloud dependency | Local + Docker first |
| Simple and usable | Single-page dashboard, narrative hero |

---

## References

- `docs/UMSM_MISSION_LOCK.md`
- `docs/USAGE_REVIEW_REPORT.md`
- `docs/ATLAS_A4_REPORT.md`
- `docs/STALENESS_POLICY.md`
- `docs/USER_GUIDE.md`
- `umsm/atlas/narrative.py`, `umsm/snapshot/composer.py`
