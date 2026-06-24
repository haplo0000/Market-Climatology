# Phase 2E Final Adjudication

**Date:** Final gate review  
**Authority:** `docs/PHASE_2E_VALIDATION_PLAN.md` §6; existing E1/E2 artifacts only  
**Inputs:** `docs/PHASE_2E_VALIDATION_REPORT.md`, `docs/PHASE_2E_E1_REPORT.md`, E2 reports, `docs/validation_artifacts/e1/`, `docs/validation_artifacts/e2/`  
**Method:** Adjudication only — no code, no tuning, no reruns

---

## Purpose

This document reviews all seven Phase 2E gates, classifies the G5 MVE parity failure, and issues a **final verdict** that may differ from the mechanical application in `PHASE_2E_VALIDATION_REPORT.md`. Mechanical verdict applied plan §6.2 literally (G5 Fail → REJECT). Adjudication asks whether that failure reflects model unfitness or an artifact/process issue, and what verdict the **substance** of the evidence supports.

---

## Gate review (existing results)

| Gate | Formal verdict | Substantive finding |
|------|----------------|---------------------|
| **G1** Independence | PASS | Mean \|ρ\| = 0.306; no unexplained \|ρ\| > 0.85; κ redundancy flags none |
| **G2** Overlap | PASS | L3–L6 opposition (κ = 0.070, W365 dissent 90.1%); L2–L4 κ = 0.067; TCU-only counterfactual κ = 0.048 |
| **G3** Episodes | PASS | 6/6 core episodes Plausible or Mixed; 0 Implausible |
| **G4** L5 | CONDITIONAL | Meta checks L5-1–L5-5 all pass; r(L5,L6) = 0.226; S1 no L6 dominance; aligned 3.5%, W365 coherence 0.258 |
| **G5** MVE parity | FAIL | 0 phase mismatches; 0 conf mismatches; 27/27 comparable exact; 3 missing MVE rows (2026-06-24) |
| **G6** Price rule | PASS | `is_price_series: true` only on `spx_close` (L6); L5 no observations |
| **G7** Process | PASS | No rule, threshold, layer, or `mve/` changes in 2E |

**Fails:** 0 substantive model failures across G1–G4, G6–G7.  
**Conditionals:** 1 (G4).  
**Formal block:** G5 (coverage gap only).

---

## G5 classification

### Question

Should G5 be classified as:

- **A.** True model failure  
- **B.** Validation process failure  
- **C.** Administrative parity failure  

### Evidence (from `parity.json` and E1 report)

| Fact | Value |
|------|-------|
| Pre-registered parity dates | 10 |
| Phase mismatches | **0** |
| Confidence mismatches | **0** |
| Missing UMSM rows | **0** |
| Missing MVE rows | **3** (2026-06-24 × L1, L2, L6) |
| Comparable checks (both DBs present) | **27** |
| Exact phase match on comparable | **27/27 (100%)** |
| MVE `daily_states` max date | **2026-06-23** |
| UMSM latest snapshot | **2026-06-24** |

Crisis and regime-spanning dates (1987, 1998, 2008, 2009, 2011, 2015, 2018, 2020, 2022) all match exactly on L1, L2, and L6 phases and confidence.

### Ruling: **C — Administrative parity failure** (primary)

**Not A — True model failure.**

Plan §5 asks: *Did the port break frozen MVE 1.3 logic for L1, L2, L6?* On every date where both systems have data, the answer is **no**. Zero phase divergence, zero confidence divergence, including Lehman (2008-10-10), COVID (2020-03-23), and 2022 inflation (2022-06-16). There is no evidence of port bug, logic drift, or systematic mismatch. Plan §6.4 explicit rejection for "MVE parity failure (port bug or data drift)" does **not** apply to this result set.

**Contributing factor — B — Validation process failure (secondary, not primary).**

Two process issues contributed to the formal G5 Fail without indicating model defect:

1. **Pre-registered date vs frozen reference coverage.** The parity date list includes `2026-06-24` as the "recent" anchor (plan §5.2), but frozen `mve.sqlite` ends `2026-06-23`. The test attempted comparison on a date the reference artifact cannot serve.
2. **Missing vs mismatch conflation.** Plan §5.4 defines Pass as "10/10 exact phase match" and Fail as "1 mismatch" or "systematic mismatch." It does not define a separate outcome for *incomparable* dates. The harness correctly reported `missing_mve` but the gate scorer treated absence of reference rows as Fail — appropriate under strict letter of §6.1 ("Any mismatch" for G5 Fail), but misleading if read as port unfaithfulness.

**Why C dominates B:** The root cause is **reference artifact staleness** relative to UMSM calendar advance (one day), not a flaw in UMSM layer logic or in the independence/overlap/episode/L5 analyses. UMSM extended one day beyond a frozen MVE snapshot that 2E was forbidden to modify. That is an administrative synchronization gap between two databases, not a measured break in ported state logic.

### G5 adjudicated gate status

| Layer | Formal (mechanical) | Adjudicated (substantive) |
|-------|-------------------|---------------------------|
| G5 | FAIL | **PASS on comparable coverage** (9/9 dates, 27/27 checks); **administrative gap** on date 10 documented |

---

## G4 conditional (sole substantive caveat)

G4 is **CONDITIONAL**, not Fail. All meta-layer checks pass. L5 is not an L6 proxy. S1 excludes L6 dominance. The conditional trigger is structural low alignment (`aligned` 3.5%, W365 coherence 0.258) — pre-registered in plan §4.4 as Conditional when episodes remain plausible (G3 PASS).

**Remediation (documented, not executed):** Treat L5 as a meta-layer reporting fragmentation and dissent; do not use L5 `aligned` phase or coherence alone as a primary risk signal; document L3–L6 perpetual dissent as structural (see `docs/PHASE_2E_E2_L5_REPORT.md`).

---

## Verdict options (plan §6.2)

| Verdict | Conditions | Met after adjudication? |
|---------|------------|-------------------------|
| **ACCEPT** | G5 Pass; G7 Pass; G1–G4, G6 all Pass or ≤1 Conditional with remediation | G5 substantively Pass; G4 Conditional with remediation written — **borderline** |
| **CONDITIONAL ACCEPT** | G5 Pass; ≤2 Conditional gates; remediation written; Phase 3 limited to state diagnostics | **Yes** |
| **REJECT** | G5 Fail (model); any Fail without remediation; >2 Conditional; G7 Fail | Only if G5 read as true model failure — **No** |

---

## Final verdict

# CONDITIONAL ACCEPT

### Justification

1. **Architecture validation succeeded on substance.** G1, G2, G3, and G6 pass. Six layers provide non-redundant views (G1), documented overlap patterns are acceptable (G2), crisis episodes tell plausible system stories (G3), and price-series isolation holds (G6). No gate indicates a broken port or forbidden rule violation.

2. **G5 is not a model failure.** Classification **C** (administrative parity failure) is supported by 27/27 exact matches on all comparable dates and zero mismatches. The only G5 defect is that frozen MVE lacks `2026-06-24` while UMSM has advanced one day. That does not demonstrate L1/L2/L6 logic divergence and must not be treated as a port bug block.

3. **G4 is the only substantive conditional.** Low L5 `aligned` share and W365 coherence are known structural properties, not rule violations. Meta-layer integrity is confirmed. Episodes (G3) remain plausible despite low alignment. One conditional is within plan tolerance.

4. **G7 holds.** No tuning or gate-gaming occurred in 2E.

5. **Why not ACCEPT.** Full ACCEPT would require treating G5 formal Fail as immaterial without reservation and ignoring that G4 documents a structural L5 property that warrants scoped Phase 3 entry. CONDITIONAL ACCEPT matches plan §6.2 when G5 passes on substance and one gate is conditional with written remediation.

6. **Why not REJECT.** REJECT under §6.2 for G5 Fail is appropriate only when parity failure indicates port bug or data drift (§6.4). Existing evidence shows neither. Rejecting on an administrative one-day reference gap would block Phase 3 for a reason unrelated to model fitness.

### Phase 3 scope under this verdict

Per plan §6.2 **CONDITIONAL ACCEPT**:

- Phase 3 may open for **state diagnostics only** (snapshot inspection, regime reporting, layer dissent analysis).
- **SPX direction forecast** and composer success metrics tied to price prediction remain **out of scope** until G4 remediation is acknowledged in Phase 3 planning and the G5 administrative gap is closed (MVE refresh to `2026-06-24` or plan amendment excluding that date from parity — administrative action outside 2E, no UMSM rule changes).

### Administrative actions (non-model, post-adjudication)

| Action | Owner | Blocks full Phase 3? |
|--------|-------|----------------------|
| Refresh frozen MVE to `2026-06-24` **or** amend parity date list to MVE max date | Ops / plan amendment | Formal G5 sign-off only |
| Acknowledge G4 L5 low-alignment remediation in Phase 3 charter | Architecture | SPX forecast gate |

Neither action requires UMSM layer logic changes.

---

## Sign-off summary

| Item | Result |
|------|--------|
| G5 failure class | **C — Administrative parity failure** (B contributing) |
| L1/L2/L6 port faithful to MVE 1.3 on comparable dates | **Yes** (27/27) |
| Model fit for gated Phase 3 entry | **Yes, conditional** |
| **Final verdict** | **CONDITIONAL ACCEPT** |

---

## References

- `docs/PHASE_2E_VALIDATION_PLAN.md`
- `docs/PHASE_2E_VALIDATION_REPORT.md`
- `docs/PHASE_2E_E1_REPORT.md`
- `docs/PHASE_2E_E2_OVERLAP_REPORT.md`
- `docs/PHASE_2E_E2_CRISIS_REPORT.md`
- `docs/PHASE_2E_E2_L5_REPORT.md`
- `docs/validation_artifacts/e1/parity.json`
