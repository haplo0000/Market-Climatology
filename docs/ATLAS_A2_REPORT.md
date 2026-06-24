# Atlas A2 Report — State Frequency and Rarity

**Status:** Implemented — descriptive corpus statistics only  
**Authority:** `docs/PHASE_4_MARKET_STATE_ATLAS_PLAN.md` §3, `docs/UMSM_MISSION_LOCK.md`  
**Date:** 2026-06-24

---

## Executive summary

Atlas A2 measures how often market-state signatures appear across the UMSM snapshot corpus. It answers: *How common is today's state? When did we last see it? How is it distributed over time?*

This is **not** predictive. Rarity labels describe **historical frequency** — never trading implications.

| Deliverable | Status |
|-------------|--------|
| State frequency engine (regime, phase tuple, L5, dissent, composite cell) | Done |
| Five-tier rarity classification | Done |
| CLI `atlas rarity` / `atlas rarity-date` | Done |
| Rarity section in `explain-nearest` / `explain-date` | Done |
| Unit tests | 6 passing (20 total atlas tests) |
| Layer / MVE changes | None |

---

## Corpus

| Metric | Value |
|--------|-------|
| Snapshots indexed | 10,208 |
| Date range | 1986-01-02 → 2026-06-24 |

---

## Implementation

### Modules

| Path | Role |
|------|------|
| `umsm/atlas/rarity.py` | Frequency index, rarity report, formatting, CLI runner |
| `umsm/atlas/explain.py` | Integrated compact rarity section before analog explanations |
| `umsm/cli/atlas.py` + `umsm/cli/main.py` | `rarity` / `rarity-date` commands |

### Frequency dimensions

| Dimension | Key |
|-----------|-----|
| **Regime** | `interaction_graph.regime_code` |
| **Phase tuple** | (L1, L2, L3, L4, L6) phases |
| **L5 phase** | L5 `quantitative_phase` |
| **Dissent signature** | Sorted set of `dissent_map` pair IDs |
| **Composite cell** | regime + phase tuple + L5 + dissent (Phase 4 plan cell key) |

### Rarity classification (pre-registered)

Based on **share of corpus days** matching the dimension key:

| Class | Frequency (% of corpus days) |
|-------|------------------------------|
| **Very Common** | ≥ 2.0% |
| **Common** | 0.5% – 2.0% |
| **Uncommon** | 0.1% – 0.5% |
| **Rare** | 0.05% – 0.1% |
| **Very Rare** | < 0.05% |

**Percentile rank** = `100 − frequency_pct` — higher means rarer (fewer days share the state).

Primary classification uses the **composite cell**. Dimension breakdown shows marginal frequency for each component.

---

## CLI usage

```bash
# Latest snapshot
python -m umsm atlas rarity

# Specific date
python -m umsm atlas rarity-date 2026-06-24
```

### Output fields

| Field | Description |
|-------|-------------|
| **count** | Days in corpus matching the key |
| **frequency** | % of total corpus days |
| **percentile** | Rarity percentile (higher = rarer) |
| **class** | Five-tier label |
| **first / most recent** | Timeline for composite cell |
| **by decade** | Composite-cell counts per decade |

### Explain integration

```bash
python -m umsm atlas explain-nearest
python -m umsm atlas explain-date DATE
```

Both now include a **Query state rarity** block before analog explanations.

---

## Spot checks (10,208-day corpus)

### Latest (2026-06-24, E8)

| Dimension | Count | Frequency | Class |
|-----------|-------|-----------|-------|
| Composite cell | 95 | 0.931% | Common |
| Regime (`growth_contraction`) | 4,140 | 40.6% | Very Common |
| Phase tuple | 96 | 0.940% | Common |
| L5 (`fragmented`) | 3,556 | 34.8% | Very Common |
| Dissent (L1-L3, L3-L6) | 117 | ~1.1% | Common |

**Timeline:** First composite occurrence 2025-02-24; all 95 in the 2020s.

**Interpretation:** Fear-vs-uptrend with this exact dissent combo is **unusual in full history** but **not ultra-rare** — it clusters in the 2020s macro regime.

### Lehman (2008-09-15, E1)

Composite cell is distinct from 2026 — different phase tuple and dissent pattern. Rarity report surfaces episode-specific frequency without implying forward outcomes.

---

## What A2 does not do

| Excluded | Reason |
|----------|--------|
| Forward returns / outcomes | Mission lock |
| "Rare therefore …" action language | Phase 4 plan §3.3 |
| Episode landmark override | Deferred — frequency is measured; episodes remain human labels |
| Coherence-extreme flag (R5) | Deferred to A3 |
| Precomputed index file | Brute-force over ~10k rows remains fast |

---

## Tests

```bash
python -m pytest tests/test_atlas_a2.py -q
```

Covers: classification buckets, percentile, index counts, occurrence timeline, decade buckets, explain section formatting.

---

## Mission compliance

| Requirement | Met |
|-------------|-----|
| Retrospective only | Yes |
| No forecasts / returns / alpha | Yes |
| No layer changes | Yes |
| No `mve/` changes | Yes |
| Frequency for regime, phase tuple, L5, dissent | Yes |
| Explain integration | Yes |

---

## References

- `docs/PHASE_4_MARKET_STATE_ATLAS_PLAN.md` §3
- `docs/ATLAS_A0_REPORT.md`
- `docs/UMSM_MISSION_LOCK.md`
