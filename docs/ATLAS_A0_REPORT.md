# Atlas A0 Report — Market State Atlas (Minimal)

**Status:** Implemented — exploration tool only  
**Authority:** `docs/PHASE_4_MARKET_STATE_ATLAS_PLAN.md`, `docs/UMSM_MISSION_LOCK.md`  
**Date:** 2026-06-24

---

## Executive summary

Atlas A0 delivers the **smallest usable** retrospective analog search over UMSM snapshots. A user can ask: *which historical days had a similar market-state description to today (or any date)?*

This is **not** a forecast, trading tool, or alpha claim. It ranks past dates by **fixed-weight state similarity** only.

| Deliverable | Status |
|-------------|--------|
| Snapshot fingerprint generation | Done |
| Fixed-weight similarity scoring | Done |
| CLI `atlas nearest` / `atlas nearest-date` | Done |
| Unit tests | 6 passing |
| Layer / MVE changes | None |

---

## Corpus

| Metric | Value |
|--------|-------|
| Snapshots indexed | 10,208 |
| Date range | 1986-01-02 → 2026-06-24 |
| Source table | `system_snapshots` (read-only) |

---

## Implementation

### Modules

| Path | Role |
|------|------|
| `umsm/atlas/core.py` | Fingerprints, similarity, nearest-neighbor search, formatting |
| `umsm/atlas/__init__.py` | Public exports |
| `umsm/cli/atlas.py` | CLI handlers |
| `umsm/cli/main.py` | `atlas` subcommand registration |
| `tests/test_atlas_a0.py` | Unit tests (no DB) |

### Fingerprint fields

Each snapshot is reduced to an `AtlasFingerprint`:

| Field | Source |
|-------|--------|
| `phases` | L1, L2, L3, L4, L6 `phase` |
| `l5_phase` | L5 `quantitative_phase` |
| `dissent_signature` | Sorted set of `dissent_map` pair IDs |
| `coherence` | L5 `cross_layer_coherence` (scalar) |
| `coherence_bucket` | `low` (<0.35), `mid` (0.35–0.70), `high` (>0.70) |
| `regime` | `interaction_graph.regime_code` |
| `polarity` | L1–L4, L6 phases mapped via `config/layers.yaml` polarity_maps |
| `macro_staleness_class` | `macro_fresh` / `macro_stale` / `mixed` (L2–L4 hours vs 30d) |

---

## Similarity scoring (pre-registered)

Weights from `docs/PHASE_4_MARKET_STATE_ATLAS_PLAN.md` §2.3 — **no learning, no returns, no optimization**.

```
similarity = 0.55×S2_norm + 0.20×S3 + 0.15×S4 + 0.05×S5 + staleness_adj
```

| Component | Definition |
|-----------|------------|
| **S2_norm** | Weighted phase match (0.12 per layer, L1–L4 + L6) / 0.60 |
| **S3** | Weighted dissent Jaccard; `L3-L6` pair weight ×0.3 |
| **S4** | Polarity cosine (L1–L4, L6) |
| **S5** | `1 − |coherence_A − coherence_B|` |
| **staleness_adj** | −0.1 if macro staleness class differs |

Maximum score (identical state, same coherence, same staleness class): **0.95**.

---

## CLI usage

```bash
# Top 10 analogs for latest snapshot
python -m umsm atlas nearest

# Top 10 analogs for a specific date
python -m umsm atlas nearest-date 2026-06-24
```

### Output fields (per analog)

- `date`
- `similarity` score
- `regime`
- phase tuple (L1–L4, L6)
- dissent summary

Header includes retrospective disclaimer.

---

## Spot checks (2026-06-24 corpus)

### Latest snapshot (2026-06-24, E8 anchor)

**Query:** `growth_contraction` | expansion / slowdown / fear / stable / uptrend | L5 fragmented | dissent L1-L3, L3-L6

**Top analogs:** 2025-03-04, 2025-08-01, 2025-08-04, … — **exact phase + dissent match**, similarity 0.9500.

**Interpretation:** Atlas surfaces prior days with the same documented fear-vs-uptrend split. No forward outcome shown.

### COVID anchor (2020-03-16, E5)

**Query:** `liquidity_contraction` | late_cycle / expansion / optimism / weak / range | fragmented | dissent L2-L4, L3-L4

**Top analogs:** Adjacent March 2020 days with identical state — expected for a tight crisis cluster.

### Inflation shock (2022-06-16, E6)

**Query:** `growth_contraction` | expansion / slowdown / fear / strong / downtrend | fragmented | multi-pair dissent

**Top analog:** 2001-02-01 (and nearby) with **identical** phase tuple and dissent signature — a rare exact multi-pair match from early 2000s.

---

## What A0 does not do

| Excluded | Reason |
|----------|--------|
| Forward returns / outcomes | Mission lock; not prediction |
| Episode matching (`atlas episode`) | Deferred to A1 |
| Cell frequency / rarity scores | Deferred to A1 |
| Precomputed index file | Brute-force over ~10k rows is fast enough for A0 |
| Diversity filter (decade spread) | Deferred per plan §5.2 |
| Learned weights | Forbidden |

---

## Tests

```bash
python -m pytest tests/test_atlas_a0.py -q
```

Covers: coherence buckets, identical > dissimilar scoring, L3-L6 dissent downweight, staleness penalty, snapshot parsing, query-date exclusion.

---

## Known limitations

1. **Adjacent-day clusters** — Many top-10 slots can be consecutive trading days with identical monthly macro phases; A1 may add diversity rules.
2. **Score ceiling 0.95** — By design (weights sum to 0.95 before staleness penalty).
3. **Regime not in combined formula** — Regime is displayed and derived from L1+L2; redundant with phase match for scoring.
4. **Brute-force scan** — Acceptable at ~10k rows; index precompute planned for later work packages.
5. **Monthly macro staleness** — Many historical twins share `macro_stale`; penalty only fires on class *mismatch*.

---

## Next steps (not in A0)

| WP | Item |
|----|------|
| A1 | `PHASE_4_ATLAS_SPEC.md`, cell browser, episode match |
| A2 | Precomputed index |
| A5 | Usage review validates analog plausibility |

---

## Mission compliance

| Requirement | Met |
|-------------|-----|
| Retrospective only | Yes — disclaimer on every run |
| No forecasts | Yes |
| No trading / alpha | Yes |
| No layer changes | Yes |
| No `mve/` changes | Yes |
| Fixed weights from Phase 4 plan | Yes |
