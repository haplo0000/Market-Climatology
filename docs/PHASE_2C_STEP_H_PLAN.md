# Phase 2C Step H — L4 Implementation Plan

**Status:** Complete  
**Estimator:** `v1-rules-l4-stage1`  
**Authority:** `docs/PHASE_2C_L4_CORPORATE_HEALTH_PLAN.md`, `docs/PHASE_2C_H0_VERIFICATION.md`

---

## Checklist

| Step | Task | Status |
|------|------|--------|
| H0 | TCU + INDPRO verified; NFIB not on FRED | ✅ |
| H1 | `series_catalog.yaml` + `fred_csv` TCU | ✅ |
| H2 | `layers.yaml` + `umsm/layers/l4.py` | ✅ |
| H3 | Composer / report / status / engine | ✅ |
| H4 | Tests `test_l4_stage1_*` | ✅ |
| H5 | `PHASE_2C_STATUS.md` | ✅ |

---

## Files changed

| File | Change |
|------|--------|
| `config/series_catalog.yaml` | `capacity_util`; indprod L4 comment |
| `config/layers.yaml` | L4 active rules + Rule L4-A |
| `umsm/ingest/fred_csv.py` | TCU CSV entry |
| `umsm/layers/l4.py` | Stage 1 estimator |
| `umsm/layers/engine.py` | L4 in latest summary |
| `umsm/snapshot/composer.py` | L4 active |
| `umsm/snapshot/report.py` | L4 phase counts + health |
| `umsm/cli/status.py` | Latest L4 |
| `tests/test_l4_stage1_*.py` | 3 test modules |

---

## Verification commands

```powershell
python -m pytest tests/test_l4_stage1_estimator.py tests/test_l4_stage1_isolation.py tests/test_l4_stage1_ingest.py -q
python -m umsm db init
python -m umsm ingest
python -m umsm layers build
python -m umsm snapshot build
python -m umsm report latest
```

---

## Frozen thresholds (`config/layers.yaml`)

See `l4.rules` — deteriorating / exceptional / weak / strong / default stable.

Confidence: `0.35 + 0.175 * core_present`; +0.15 if `business_optimism` present; cap 0.80.
