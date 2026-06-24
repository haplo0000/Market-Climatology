"""Coarse five-regime classification from L1 + L2 phases (Phase 2A rules)."""

from __future__ import annotations


def classify_regime(l1_phase: str, l2_phase: str) -> tuple[str, float]:
    if l1_phase == "contraction" and l2_phase == "contraction":
        return "dislocation", 0.75
    if l1_phase == "contraction":
        return "liquidity_contraction", 0.70
    if l2_phase == "contraction":
        return "growth_contraction", 0.70
    if l1_phase == "late_cycle" and l2_phase in ("slowdown", "contraction"):
        return "liquidity_contraction", 0.60
    if l1_phase == "late_cycle":
        return "liquidity_contraction", 0.55
    if l2_phase == "slowdown":
        return "growth_contraction", 0.55
    if l1_phase == "expansion" and l2_phase == "expansion":
        return "liquidity_expansion", 0.60
    return "growth_expansion", 0.50
