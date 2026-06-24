"""L5 Quantitative Relationships — Stage 1: cross-layer structure from layer states only (Rule L5-A)."""

from __future__ import annotations

from typing import Any

ESTIMATOR_VERSION = "v1-rules-l5-stage1"

UPSTREAM_LAYERS = ("L1", "L2", "L3", "L4", "L6")


def _polarity(layer_code: str, phase: str | None, maps: dict[str, Any]) -> int | None:
    if phase is None:
        return None
    layer_map = maps.get(layer_code, {})
    if phase not in layer_map:
        return None
    return int(layer_map[phase])


def _pair_id(a: str, b: str) -> str:
    return f"{a}-{b}" if a < b else f"{b}-{a}"


def _agreement_score(
    layers: dict[str, dict[str, Any]],
    maps: dict[str, Any],
    min_conf: float,
) -> tuple[float, int, dict[str, int]]:
    signed_sum = 0.0
    weight_sum = 0.0
    polarities: dict[str, int] = {}
    for code in UPSTREAM_LAYERS:
        st = layers.get(code)
        if not st:
            continue
        conf = float(st.get("confidence") or 0.0)
        if conf < min_conf:
            continue
        pol = _polarity(code, st.get("phase"), maps)
        if pol is None:
            continue
        polarities[code] = pol
        if pol == 0:
            weight_sum += conf * 0.5
        else:
            signed_sum += pol * conf
            weight_sum += conf
    if weight_sum <= 0:
        return 0.0, 0, polarities
    coherence = abs(signed_sum) / weight_sum
    if not polarities:
        return 0.0, 0, polarities
    # modal polarity count among voting layers (exclude neutral from mode)
    non_neutral = [p for p in polarities.values() if p != 0]
    if not non_neutral:
        agreement_count = sum(1 for p in polarities.values() if p == 0)
    else:
        modal = max(set(non_neutral), key=non_neutral.count)
        agreement_count = sum(1 for p in polarities.values() if p == modal)
    return coherence, agreement_count, polarities


def _dissent_pairs(
    polarities: dict[str, int],
    layers: dict[str, dict[str, Any]],
    min_conf: float,
) -> list[dict[str, Any]]:
    pairs: list[dict[str, Any]] = []
    codes = [c for c in UPSTREAM_LAYERS if c in polarities]
    for i, a in enumerate(codes):
        for b in codes[i + 1 :]:
            pa, pb = polarities[a], polarities[b]
            if pa == 0 or pb == 0 or pa * pb >= 0:
                continue
            ca = float(layers[a].get("confidence") or 0.0)
            cb = float(layers[b].get("confidence") or 0.0)
            if ca < min_conf or cb < min_conf:
                continue
            strength = min(ca, cb) * abs(pa - pb) / 2.0
            pairs.append(
                {
                    "pair": _pair_id(a, b),
                    "source_layers": [a, b],
                    "polarities": {a: pa, b: pb},
                    "dissent_strength": round(strength, 4),
                    "reason": "opposing_polarity",
                }
            )
    return pairs


def _redundancy_flags(
    polarities: dict[str, int],
    layers: dict[str, dict[str, Any]],
    cfg_pairs: list[list[str]],
    min_conf: float,
) -> list[dict[str, Any]]:
    flags: list[dict[str, Any]] = []
    for entry in cfg_pairs:
        a, b = entry[0], entry[1]
        reason = entry[2] if len(entry) > 2 else "registered_overlap"
        if a not in polarities or b not in polarities:
            continue
        pa, pb = polarities[a], polarities[b]
        ca = float(layers[a].get("confidence") or 0.0)
        cb = float(layers[b].get("confidence") or 0.0)
        if pa == pb and ca >= min_conf and cb >= min_conf:
            flags.append(
                {
                    "pair": _pair_id(a, b),
                    "reason": reason,
                    "same_polarity": True,
                    "both_confidence_high": True,
                }
            )
    return flags


def _transition_summary(
    layers: dict[str, dict[str, Any]],
    prior_layers: dict[str, dict[str, Any]] | None,
    prior_as_of: str | None,
) -> dict[str, Any]:
    flipped: list[str] = []
    if prior_layers:
        for code in UPSTREAM_LAYERS:
            cur = layers.get(code, {}).get("phase")
            prev = prior_layers.get(code, {}).get("phase")
            if cur is not None and prev is not None and cur != prev:
                flipped.append(code)
    co_transition = len(flipped) >= 2
    return {
        "flip_count": len(flipped),
        "co_transition": co_transition,
        "flipped_layers": flipped,
        "prior_as_of": prior_as_of,
    }


def _leading_lagging(
    flipped: list[str],
    history: dict[str, list[tuple[str, str]]],
    window: int,
) -> tuple[list[str], list[str]]:
    """Heuristic: leading flipped today while registered partner had not flipped in window."""
    leading: list[str] = []
    lagging: list[str] = []
    if not flipped or not history:
        return leading, lagging
    for code in flipped:
        for partner in UPSTREAM_LAYERS:
            if partner == code:
                continue
            partner_hist = history.get(partner, [])
            recent = partner_hist[-window:] if window > 0 else partner_hist
            if len(recent) < 2:
                continue
            partner_flipped_recently = any(
                recent[i][1] != recent[i - 1][1] for i in range(1, len(recent))
            )
            if not partner_flipped_recently:
                leading.append(code)
            elif code in flipped and partner_flipped_recently:
                lagging.append(code)
    leading = sorted(set(leading))
    lagging = sorted(set(lagging) - set(leading))
    return leading, lagging


def _regime_consistency(
    layers: dict[str, dict[str, Any]],
    coherence: float,
    polarities: dict[str, int],
) -> str:
    from umsm.snapshot.regime import classify_regime

    l1 = layers.get("L1", {}).get("phase") or "expansion"
    l2 = layers.get("L2", {}).get("phase") or "expansion"
    regime_code, _ = classify_regime(l1, l2)

    positive_regimes = {"liquidity_expansion", "growth_expansion"}
    negative_regimes = {"liquidity_contraction", "dislocation", "growth_contraction"}

    non_neutral = [p for p in polarities.values() if p != 0]
    majority_negative = (
        len(non_neutral) > 0 and sum(1 for p in non_neutral if p < 0) > len(non_neutral) / 2
    )

    if regime_code in positive_regimes and coherence < 0.40 and majority_negative:
        return "inconsistent"
    if regime_code in negative_regimes and coherence >= 0.70:
        return "partial"

    l1_pol = polarities.get("L1")
    l2_pol = polarities.get("L2")
    if regime_code in positive_regimes and l1_pol == l2_pol == 1:
        if len(polarities) > 2 and coherence < 0.70:
            return "partial"
        return "consistent"
    if regime_code in negative_regimes and l1_pol is not None and l2_pol is not None:
        if l1_pol <= 0 and l2_pol <= 0:
            return "consistent"
        return "partial"
    if regime_code == "dislocation":
        return "partial" if coherence >= 0.40 else "inconsistent"
    return "partial"


def _resolve_phase(
    coherence: float,
    tension: float,
    transition: dict[str, Any],
    redundancy_flags: list[dict[str, Any]],
    rules: dict[str, Any],
) -> str:
    if (
        transition.get("co_transition")
        and transition.get("flip_count", 0) >= rules["transitioning"]["co_transition_min"]
    ):
        return "transitioning"
    if (
        coherence >= rules["redundant"]["agreement_min"]
        and len(redundancy_flags) >= rules["redundant"]["redundancy_min"]
    ):
        return "redundant"
    if coherence <= rules["fragmented"]["agreement_max"] and tension >= rules["fragmented"]["tension_min"]:
        return "fragmented"
    if coherence >= rules["aligned"]["agreement_min"] and tension <= rules["aligned"]["tension_max"]:
        return "aligned"
    return rules.get("default", "mixed")


def _l5_confidence(
    layers: dict[str, dict[str, Any]],
    min_conf: float,
) -> float:
    valid = sum(
        1
        for code in UPSTREAM_LAYERS
        if layers.get(code, {}).get("phase") is not None
        and float(layers.get(code, {}).get("confidence") or 0.0) >= min_conf
    )
    confs = [
        float(layers[code].get("confidence") or 0.0)
        for code in UPSTREAM_LAYERS
        if code in layers and layers[code].get("phase") is not None
    ]
    mean_conf = sum(confs) / len(confs) if confs else 0.0
    staleness = [
        float(layers[code].get("staleness_hours") or 0.0)
        for code in UPSTREAM_LAYERS
        if code in layers
    ]
    max_stale = max(staleness) if staleness else 0.0
    score = 0.25 * (valid / 5.0) + 0.15 * mean_conf
    if max_stale > 720:
        score -= 0.10
    return min(max(score, 0.0), 0.75)


def estimate_l5(
    _conn,
    as_of: str,
    cfg: dict[str, Any],
    *,
    upstream_states: dict[str, dict[str, Any]] | None = None,
    prior_upstream_states: dict[str, dict[str, Any]] | None = None,
    prior_as_of: str | None = None,
    phase_history: dict[str, list[tuple[str, str]]] | None = None,
) -> dict[str, Any]:
    """Estimate L5 from upstream layer states only — never reads observations (Rule L5-A)."""
    l5_cfg = cfg["l5"]
    rules = l5_cfg["rules"]
    min_conf = float(l5_cfg.get("min_confidence_for_vote", 0.35))
    maps = l5_cfg["polarity_maps"]
    window = int(l5_cfg.get("transition_window_days", 5))

    layers = upstream_states or {}
    transition = _transition_summary(layers, prior_upstream_states, prior_as_of)
    coherence, agreement_count, polarities = _agreement_score(layers, maps, min_conf)
    dissent_pairs = _dissent_pairs(polarities, layers, min_conf)
    tension = (
        sum(p["dissent_strength"] for p in dissent_pairs) / len(dissent_pairs)
        if dissent_pairs
        else 0.0
    )
    redundancy_flags = _redundancy_flags(
        polarities, layers, l5_cfg.get("redundancy_pairs", []), min_conf
    )
    leading, lagging = _leading_lagging(
        transition.get("flipped_layers", []), phase_history or {}, window
    )
    regime_consistency = _regime_consistency(layers, coherence, polarities)
    phase = _resolve_phase(coherence, tension, transition, redundancy_flags, rules)
    confidence = _l5_confidence(layers, min_conf)

    staleness_vals = [
        float(layers[code].get("staleness_hours") or 0.0)
        for code in UPSTREAM_LAYERS
        if code in layers
    ]
    staleness = max(staleness_vals) if staleness_vals else None

    upstream_inputs = {
        code: {
            "phase": layers[code].get("phase"),
            "confidence": layers[code].get("confidence"),
            "field": layers[code].get("field"),
        }
        for code in UPSTREAM_LAYERS
        if code in layers
    }

    return {
        "layer": "L5",
        "status": l5_cfg["status"],
        "field": l5_cfg["field"],
        "phase": phase,
        "confidence": round(confidence, 4),
        "staleness_hours": staleness,
        "cross_layer_coherence": round(coherence, 4),
        "system_tension_score": round(tension, 4),
        "agreement_count": agreement_count,
        "dissent_pairs": dissent_pairs,
        "redundancy_flags": redundancy_flags,
        "regime_consistency": regime_consistency,
        "transition_summary": transition,
        "leading_layers": leading,
        "lagging_layers": lagging,
        "inputs": upstream_inputs,
        "stage": "2D-1",
        "estimator_version": ESTIMATOR_VERSION,
        "rule_l5a": l5_cfg.get("rule_l5a", "layer_states_only"),
    }
