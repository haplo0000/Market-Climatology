# MVE Critique — Pre-Implementation Review

**Document type:** Critical audit of the Minimum Viable Experiment  
**Status:** Review only. No code.  
**Subject:** 3-layer historical backtest (L1, L2, L6) with 3 fixed transition edges, SQLite, rule-based states

---

## Purpose

The accepted MVE tests one sentence:

> *Can slow subsystems be represented as independent layer states whose transitions predict other layer states better than persistence?*

Before writing code, this document challenges whether the MVE can **trustably** answer that question — or whether it will produce misleading go/no-go signals.

---

## 1. False Positives — Premise “Supported” When It Shouldn’t Be

A false positive means the MVE passes, Phase 2 gets green-lit, and the full platform is built on an illusion.

### 1.1 Shared FRED Origin (Single Observatory, Three Labels)

L1 and L2 both ingest FRED series that are **economically entangled by construction** (financial conditions ↔ growth). Low correlation between *derived enums* does not prove independent observatories — it may prove the bucketing rules decorrelate the same underlying cycle.

**Risk:** Pass on `layer_independence` while still modeling one latent factor (business cycle) three ways.

### 1.2 Rule Thresholds Encode Hindsight

Rule-based `credit_cycle_phase` / `growth_phase` / `market_structure` will be tuned against known episodes (2008, 2020, 2022). Even one conscious iteration embeds researcher priors.

**Risk:** Edges appear to “predict” transitions because rules were written to label those transitions after the fact.

### 1.3 Wide Lag Windows Absorb Everything

| Edge | Lag window |
|------|------------|
| L1 → L2 | 90–270 days |
| L1 → L6 | 30–120 days |
| L2 → L6 | 30–180 days |

A 270-day window after “late cycle” will eventually overlap almost any slowdown. **Timing becomes non-falsifiable.**

**Risk:** `transition_hit_rate > 0.55` reflects window width, not structural understanding.

### 1.4 Partial Credit Inflates Hit Rate

`transition_hit = 0.5` when directionally right but enum wrong makes the metric generous. Coarse enums (3 values each) plus partial credit can push marginal edges over 0.55.

**Risk:** Pass criteria met without precise state-transition understanding.

### 1.5 Multiple Testing — “1 of 3 Edges”

Pre-registering three edges but requiring only **one** to pass invites false discovery at ~25%+ under null (roughly, if edges are independent — they are not).

**Risk:** One lucky edge (likely L1→L2, the most conventional macro story) licenses the entire UMSM architecture.

### 1.6 Beating Persistence Is a Low Bar for Slow Variables

Macro and credit phases **persist** for quarters. Predicting “eventually still in contraction” or calling a turn one quarter early can beat persistence without actionable structural insight.

**Risk:** `beats persistence` validates inertia forecasting, not cross-layer dynamics.

### 1.7 L6 Trend Is a Lagging Summary of L1/L2

SPX trend often follows credit and macro with lag. L6 may appear to “confirm” L1→L2 transmission while adding **no independent information** — just delayed price reflection of the same factor.

**Risk:** Three-layer pass with effective degrees of freedom ≈ 1.

### 1.8 Point-in-Time Leakage (Implementation Risk)

FRED revisions, incorrect `release_date` handling, or using final GDP instead of first print will leak future information into states.

**Risk:** Inflated transition accuracy that vanishes in live Phase 2.

### 1.9 Bull-Market Sample Bias (2005–2024)

Much of the sample is recovery/expansion. Rare L1 `contraction` episodes produce **small N** for the highest-value edges. Surviving edges may be those that fire often in benign conditions (high nominal hit rate, low information).

**Risk:** Pass driven by abundant “no change” and expansion-path episodes.

### 1.10 MVE Does Not Test the Actual v1.1 Premise

v1.1 claims **six disciplines**, **interaction graph learning**, **SystemSnapshot as primary artifact**, and **dual-loop intelligence**. A 3-layer static backtest can pass while none of that works.

**Risk:** Scope creep in interpretation — “MVE passed” ≠ “UMSM v1.1 validated.”

---

## 2. False Negatives — Premise “Falsified” When It Could Be Valid

A false negative kills the project or forces unnecessary pivot when the full model might succeed.

### 2.1 Three Layers ≠ Six-Layer Premise

Independence and transitions may only appear with **L3 (psychology)** or **L4 (fundamentals)** in the stack. Credit and macro can look redundant until sentiment or earnings decouple them (e.g., 2021 expansion + fear, 2022 macro pain + positioning extremes).

**Risk:** Reject unified model because the minimal slice was too minimal.

### 2.2 Rule-Based States Are a Straw Man

The platform allows evolving estimators; MVE freezes crude thresholds. True subsystem structure might exist but be **unrepresentable in 3-value enums**.

**Risk:** Falsify the representation, not the premise.

### 2.3 Wrong Lag Specification

True transmission paths (credit → earnings → price) may exceed 270 days or operate at mixed frequencies. Fixed windows miss delayed causality.

**Risk:** Correct mechanism, failed test.

### 2.4 L6 Stripped to Trend-Only

Full L6 includes breadth, volume character, intermarket confirmation. Trend-only L6 is **deliberately weak** — may add no lift in MVE while full technical state would integrate meaningfully with L1/L2.

**Risk:** Kill criterion “L6 adds zero lift” fails a gutted layer, not the designed L6.

### 2.5 Quarterly L2 Updates Create Sparse Transitions

L2 `growth_phase` may change a handful of times per decade in a 3-bucket enum. **N < 30** for L2-involved edges is plausible on backtest.

**Risk:** Insufficient power → fail, not falsify.

### 2.6 Correlation Kill Misreads Necessary Coupling

L1 and L2 **should** correlate during coherent cycles. Independence metric penalizes expected coupling. A system model should explain correlation structure, not eliminate it.

**Risk:** `|ρ| > 0.85` triggers kill during normal expansion when layers correctly agree.

### 2.7 Static Test Cannot Falsify “Recursive Learning”

The core v1.1 differentiator is **learning over time**. MVE has no learning loop. Failing MVE says nothing about whether recursive intelligence would improve a weak baseline.

**Risk:** False negative on learning premise that MVE never tests.

### 2.8 US-Centric, Single-Index Symptom Layer

Global cycles, sector rotation, and non-US credit can break US-only L1/L2→SPX links while a broader system model remains valid.

**Risk:** Geographic/asset narrowness produces fail.

### 2.9 Persistence Baseline Can Be Too Strong

If phases are sticky, beating persistence requires calling rare turns — the hardest prediction problem. A model with **genuine but weak** edge (-2pp vs persistence) fails 0.55 threshold.

**Risk:** Reject weak-but-real structure.

---

## 3. Kill Criteria — Too Aggressive?

| Kill criterion | Verdict | Rationale |
|----------------|---------|-----------|
| **All layer pairs \|ρ\| > 0.85** | **Too aggressive** | L1–L2 correlation > 0.85 is *expected* in a coherent cycle. Kill should require **unexplained** redundancy (high ρ *and* no transition lift *and* no lag structure), not raw correlation alone. |
| **No edge beats persistence after 2 rule iterations** | **Slightly aggressive** | Two iterations cap overfitting but may be insufficient to find viable enums. Better: fixed rules on **train**, one refinement on **validation**, test on **holdout** — not “2 tries then die.” |
| **L6 adds zero lift** | **Too aggressive as stated** | “Zero lift” is undefined without a regression spec (e.g., incremental R² of L6 given L1/L2). Noise can hide small true lift; measurement must be specified before code. |
| **Premise falsified if all edges fail** | **Too aggressive** | All three edges could fail due to bad lags, bad enums, or wrong layers — not due to absent market structure. Should trigger **MVE redesign**, not project abort. |

### Recommended kill refinements

- **Kill A (redundancy):** Mean |ρ| > 0.85 **and** no edge beats persistence **and** L6 adds no incremental transition lift → redundancy collapse.  
- **Kill B (leakage):** Detected look-ahead on audit → halt, fix pipeline, rerun.  
- **Kill C (project):** Only after **two** MVE redesigns fail on holdout — not first fail.

---

## 4. Pass Criteria — Too Weak?

| Pass criterion | Verdict | Rationale |
|----------------|---------|-----------|
| **`layer_independence ≥ 0.15`** | **Too weak** | Allows mean |ρ| = 0.85. Bar is cosmetic. Minimum should be **no pair > 0.85 without documented lag** OR mean |ρ| < 0.60. |
| **1 of 3 edges > 0.55** | **Too weak** | Single edge, no multiplicity correction, no holdout. Require **pre-registered primary edge** (L1→L2) to pass **plus** holdout confirmation. |
| **`transition_hit_rate > 0.55`** | **Borderline** | With 0.5 partial credit and 3-class enums, ~0.55 may be noise at N=30. Require **N ≥ 50** for primary edge and **binomial p < 0.10** vs 0.50. |
| **Beat persistence only** | **Too weak** | Add **beat random phase** and **beat lagged copy** (predict target from source phase shifted by median lag). |
| **N ≥ 30** | **Too weak** | Standard errors at N=30 and 0.55 rate span ~0.09. Use N ≥ 50 primary, N ≥ 30 secondary. |
| **No walk-forward / holdout** | **Too weak** | Full-sample backtest is in-sample fitting. Minimum: **train 2005–2018, test 2019–2024** (or walk-forward by year). |
| **No leakage audit** | **Too weak** | Pass without point-in-time verification is unreliable. |

### Recommended pass refinements

**Tier 1 (proceed to Phase 2):**

1. **Primary edge L1→L2** beats persistence and random on **holdout** (2019–2024) with N ≥ 30 holdout episodes.  
2. Mean |ρ| < 0.70 **or** high-ρ pairs have significant Granger/lag transition lift.  
3. Leakage audit clean on 20 random dates.  
4. **Secondary:** at least one other edge directionally consistent on full sample (exploratory, not gated).

**Tier 2 (MVE pass, Phase 2 scoped down):**

- Primary edge passes in-sample only → proceed with **reduced scope** (4 layers, no L6 forecast path), not full six-layer build.

---

## 5. What a Skeptic Would Say

### “This isn’t a model — it’s a macro blog with extra steps.”

Three hand-coded FRED rules and a moving-average trend on SPX are standard macro commentary. Passing does not demonstrate a **system** — it demonstrates that credit often precedes growth and growth eventually affects prices. That is consensus economics, not a research platform.

### “You’re testing labels, not the market.”

Enums like `late_cycle` are human constructs. Success means the labeling scheme is internally consistent, not that markets decompose into six true subsystems.

### “Pass/fail is asymmetrically meaningless.”

- **Pass:** licenses months of engineering (Postgres, six layers, dual loops) on ~500 lines of Python and one lucky edge.  
- **Fail:** blamed on “toy MVE” and redesigned until something passes — unfalsifiable in practice.

### “Independence and prediction are contradictory goals.”

You want layers to be independent *and* predictive of each other. High predictive coupling **requires** statistical dependence. The MVE punishes correlation and rewards transition prediction — it cannot reconcile both without careful partial-lift metrics.

### “No learning, no recursion, no intelligence.”

The project is named around recursive intelligence. The MVE explicitly excludes learning. A skeptic would say: *you’re validating the weather map legend, not the forecast model.*

### “2005–2024 is one draw from history.”

One regime path (QE era, zero rates, violent tightening). Any edge is single-sample econometrics. Phase 2 built on MVE pass is **overfitting to US post-GFC history**.

### “Falsification is not credible.”

If MVE fails, you will widen lags, add a fourth layer, or soften thresholds. If it passes, you will cite it as scientific validation. The experiment has no pre-registered lock-in unless this critique’s refinements are adopted **before** code.

### “The real product is still SPX direction with macro lipstick.”

L6 in the MVE is trend on SPX. L1→L6 and L2→L6 edges test whether macro labels predict trend changes. That is **index timing in disguise** — exactly what v1.1 claims to avoid. Passing L1→L6 may validate the scanner drift the architecture warns against.

### Skeptic’s one-line summary

> *A 3-rule FRED dashboard that can call one macro relationship slightly better than “no change” does not justify building a six-layer recursive market intelligence platform.*

That summary is harsh but directionally fair. The MVE must be scoped as **necessary but not sufficient** — a cheap filter, not a coronation.

---

## 6. What the MVE Can Honestly Claim

| If MVE passes (with tightened criteria) | If MVE fails |
|----------------------------------------|--------------|
| Worth building **ingestion + state pipeline** for L1/L2/L6 | Do **not** abort UMSM on first fail |
| Cross-layer state transitions are **measurable** in principle | Redesign enums, lags, or layers |
| FRED + point-in-time is feasible | Check leakage before blaming premise |
| Layers are **not trivially identical** labels | Document **why** edges failed |
| Phase 2 budget is justified for **data/state work** | Avoid Phase 2 **forecast/learning** until redesigned MVE passes holdout |

| MVE cannot claim | Regardless of outcome |
|------------------|----------------------|
| Six-layer model validated | — |
| Recursive learning will work | — |
| No scanner drift risk | — |
| Trading edge plausible | — |
| Causal mechanisms identified | — |

---

## 7. Pre-Code Checklist (Adopt Before Implementation)

Lock these in writing **before** `run.py` exists:

- [ ] **Primary edge:** L1→L2 only is gate; L1→L6 and L2→L6 are exploratory  
- [ ] **Holdout split:** train end 2018-12-31, test 2019+ (or walk-forward annual)  
- [ ] **No partial credit** on primary edge (1.0 / 0.0 only) for gate decision  
- [ ] **N ≥ 50** on train for primary edge before looking at test  
- [ ] **Kill:** mean |ρ| > 0.85 **and** primary edge fails holdout **and** no L6 incremental lift (defined as Δ hit rate ≥ 0.03)  
- [ ] **Leakage audit:** 20 random dates, manual or scripted `release_date` check  
- [ ] **Rule freeze:** document thresholds in `config.yaml` before first backtest; one validation refinement allowed, test on holdout only  
- [ ] **Verdict labels:** `proceed_phase_2` / `redesign_mve` / `insufficient_power` — never `premise_falsified` on first run  

---

## 8. Verdict on the MVE Design

| Dimension | Assessment |
|-----------|------------|
| **Direction** | Correct — cheap filter before cathedral build |
| **Default pass bar** | Too weak — will false-positive without §4 refinements |
| **Default kill bar** | Mixed — correlation kill too harsh; “all edges fail” too harsh |
| **False positive risk** | **High** without holdout and primary-edge discipline |
| **False negative risk** | **Moderate** — may reject valid full model via weak toy |
| **Skeptic fairness** | MVE is **necessary**; it is **not sufficient** for v1.1 claims |

**Recommendation:** Implement the MVE only after adopting §7 checklist. Treat pass as **authorization to build state infrastructure**, not as proof of unified market-system intelligence.

---

*Companion: accepted MVE design (conversation), `MODEL_INTELLIGENCE_METRICS.md`, `PHASE_1_REVIEW.md`.*
