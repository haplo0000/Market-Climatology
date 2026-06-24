# Unified Market System Model (UMSM)

**Version:** 1.1 (P0 revisions applied)  
**Status:** Phase 1 complete — ready for Phase 2 planning

---

## What This Is

UMSM is a **research platform** for modeling financial markets as a **complex system of interacting subsystems**. The model is the asset.

**Primary artifact:** the daily **SystemSnapshot** — all layer states, interaction graph, regime, staleness, and dissent. Inspect via `umsm snapshot`.

**Derived outputs:** probabilistic forecasts (price, credit, recession risk, etc.), scores, and eventual trade ideas — downstream, not primary.

This is explicitly **not**:

- A trading bot
- A market scanner
- A signal generator
- A backtest engine (in Phase 1)

It **is**:

- A structured framework for connecting disciplines that usually operate in silos
- A hypothesis-testing environment for cross-layer causality and interaction
- A recursive learning system that improves attribution, not just accuracy
- A foundation for determining whether a unified market-system model can produce a **measurable, explainable edge**

---

## Core Premise

Markets are complex adaptive systems. Six established disciplines each study a portion of the same whole:

| Layer | Discipline | Domain |
|-------|-----------|--------|
| 1 | Central Banks | Money & Credit |
| 2 | Economists | Macroeconomics |
| 3 | Behavioral Economists | Psychology |
| 4 | Fundamental Analysts | Companies |
| 5 | Quantitative Analysts | Statistical Relationships |
| 6 | Technical Analysts | Price Behavior |

These disciplines are not competing worldviews. They are **partial observatories** on the same system. UMSM exists to discover how they connect.

---

## Working Hypothesis (To Be Tested)

```
Money & Credit
      ↓
Macroeconomics
      ↓
Psychology
      ↓
Companies
      ↓
Quantitative Relationships
      ↓
Technical Price Behavior
      ↓
Market Forecast
```

This linear hierarchy is a **starting hypothesis**, not a design constraint. The architecture must support:

- Feedback loops (price → psychology → policy)
- Lateral interactions (credit ↔ companies)
- Regime-dependent dominance (which layer matters when)
- Simultaneous rather than sequential causation

---

## Weather Analogy (Architectural Only)

We use weather forecasting as a **systems-design template**, not as a claim that markets behave like weather.

| Weather System | Market System |
|----------------|---------------|
| Ocean temperatures | Money & credit conditions |
| Atmospheric pressure | Macro regime |
| Humidity / wind patterns | Sentiment & positioning |
| Local terrain | Sector / company fundamentals |
| Statistical climate models | Quant relationships |
| Rainfall at a point | Price at a timestamp |

**Rainfall is important, observable, and not the focus.** The focus is the system that produces rainfall. Price is analogous to rainfall.

---

## Recursive Intelligence Loop

The platform must learn continuously:

```
Observe State → Generate Forecast → Track Outcome → Compare Prediction vs Reality
      → Post-Mortem → Identify Important Layers → Identify Important Interactions
      → Recommend Adjustments → Repeat
```

The system must eventually answer:

- What did we predict?
- What happened?
- Which layer was right? Which was wrong?
- Which combinations were predictive?
- Which interactions mattered most?
- What relationships appear strongest?

---

## Repository Structure (Phase 1)

```
Market-Model/
├── README.md                          ← You are here
└── docs/
    ├── ARCHITECTURE.md                ← System design, components, data flow
    ├── LAYER_DEFINITIONS.md           ← Six layers: scope, inputs, outputs, failure modes
    ├── RESEARCH_ROADMAP.md            ← Phased implementation plan
    ├── DATA_SOURCES.md                ← Recommended data by layer
    ├── SCORING_FRAMEWORK.md           ← How layers and forecasts are scored
    ├── MODEL_INTELLIGENCE_METRICS.md  ← How model learning is measured (no trading metrics)
    ├── MVE_CRITIQUE.md                ← Critical audit of minimum viable experiment
    ├── RECURSIVE_LEARNING.md          ← Post-mortem and feedback loop design
    ├── DATABASE_SCHEMA.md             ← Proposed persistence model
    └── PHASE_1_REVIEW.md              ← Critical audit + P0 revision log
```

---

## Phase 1 Deliverables (Complete)

| # | Deliverable | Location |
|---|-------------|----------|
| 1 | README | `README.md` |
| 2 | Architecture | `docs/ARCHITECTURE.md` |
| 3 | Layer definitions | `docs/LAYER_DEFINITIONS.md` |
| 4 | Research roadmap | `docs/RESEARCH_ROADMAP.md` |
| 5 | Data-source recommendations | `docs/DATA_SOURCES.md` |
| 6 | Scoring framework | `docs/SCORING_FRAMEWORK.md` |
| 7 | Recursive learning framework | `docs/RECURSIVE_LEARNING.md` |
| 8 | Database schema | `docs/DATABASE_SCHEMA.md` |
| 9 | Model intelligence metrics | `docs/MODEL_INTELLIGENCE_METRICS.md` |

---

## Key Architectural Decisions (V1)

1. **SystemSnapshot is the primary artifact** — daily materialized; `umsm snapshot` is the default CLI command
2. **Layer isolation with explicit interfaces** — Each layer produces structured state, not trade signals
3. **L5 stub in Phase 2** — placeholder only; no fabricated quant intelligence before upstream layers exist
4. **Price data L6-only at T0** — no raw OHLCV for L1–L5 at minimum viable tier
5. **Interaction graph, not just hierarchy** — Edges between layers are first-class entities with weights that evolve
6. **Dual learning loops** — System loop (state transitions) is primary; output loop (forecasts) is secondary
7. **Probabilistic outputs everywhere** — Distributions and confidence intervals required
8. **Attribution before optimization** — Heuristic attribution until Shapley; no false causal claims
9. **Five regimes** — including `dislocation`; regime-conditional weights and scoring
10. **Human-in-the-loop by design** — Humans approve structural changes

---

## Known Weaknesses & Open Questions

See `docs/ARCHITECTURE.md` § Critical Assumptions & Weaknesses for the full analysis. Headline risks:

- **Causal attribution is fundamentally hard** — correlation across layers will be mistaken for causation
- **Layer boundaries are artificial** — macro and credit are deeply entangled
- **Data heterogeneity** — frequencies range from real-time (price) to quarterly (earnings) to annual (policy frameworks)
- **Regime non-stationarity** — relationships that held for decades can break in a quarter
- **Recursive overfitting** — a system that learns from its own errors can optimize for noise
- **No ground truth for "correct layer"** — post-mortems require judgment, not just metrics

---

## Can This Produce a Trading Edge?

**Honest answer: unknown. Testable.**

UMSM V1 does not claim an edge. It establishes whether:

1. Cross-layer state can be represented consistently
2. Layer-level forecasts can be scored independently
3. Interaction weights can be learned without collapsing into a black box
4. Attribution quality correlates with forecast improvement over time

If those four conditions hold, a trading edge becomes a **downstream engineering problem** — not a research problem. If they fail, we learn *where* the unified model breaks, which is itself valuable.

---

## Next Steps

Proceed to Phase 2 per `docs/RESEARCH_ROADMAP.md`:

1. Stand up database per `docs/DATABASE_SCHEMA.md` (including `system_snapshots`)
2. Implement observation engine; ingest per DATA_SOURCES layer-purity rules
3. Build layer state estimators L1–L4, L6; L5 stub only
4. Daily snapshot composer before any forecast pipeline
5. Default CLI: `umsm snapshot`

---

## License & Disclaimer

Research platform. Not financial advice. All forecasts are hypotheses under test.
