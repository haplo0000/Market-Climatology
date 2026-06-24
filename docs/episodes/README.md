# Episode Library — UMSM Stress Windows

**Purpose:** Historical explainability for known market stress periods  
**Source:** Phase 2E WP3 pre-registered episodes (E1–E8)  
**Method:** Descriptive only — ratings from `docs/PHASE_2E_E2_CRISIS_REPORT.md`

---

## Usage

```powershell
python -m umsm report episodes
python -m umsm report episode E1
python -m umsm report episode 2008-09-15
```

---

## Catalog

| ID | Primary date | Name | 2E system rating | Doc |
|----|--------------|------|------------------|-----|
| E1 | 2008-09-15 | GFC / Lehman | Plausible | [E01](E01_GFC_LEHMAN.md) |
| E2 | 2011-08-08 | 2011 downgrade | Mixed | [E02](E02_2011_DOWNGRADE.md) |
| E3 | 2015-08-24 | China/oil scare | Mixed | [E03](E03_2015_CHINA_OIL.md) |
| E4 | 2018-12-24 | Fed scare | Mixed | [E04](E04_2018_FED_SCARE.md) |
| E5 | 2020-03-16 | COVID crash | Mixed | [E05](E05_COVID_CRASH.md) |
| E6 | 2022-06-16 | Inflation shock | Mixed | [E06](E06_2022_INFLATION.md) |
| E7 | 2023-03-10 | SVB | Mixed | [E07](E07_SVB_2023.md) |
| E8 | 2026-06-24 | Latest sanity | Plausible | [E08](E08_LATEST_SANITY.md) |

---

## How to read an episode page

Each page lists **anchor phases** from validation (not live re-scored). Use `umsm report episode` for **current DB** narrative on the primary date.

**Mixed** means partial staleness or phase lag — not system failure.

---

## References

- `docs/PHASE_2E_E2_CRISIS_REPORT.md`
- `umsm/snapshot/episodes.py`
