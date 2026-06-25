"""UI presentation helpers — display names, tones, brief copy. No UMSM logic."""

from __future__ import annotations

from umsm.atlas.narrative import _phase_phrase

LAYER_DISPLAY_NAMES: dict[str, str] = {
    "L1": "L1 Credit",
    "L2": "L2 Macro",
    "L3": "L3 Psychology",
    "L4": "L4 Business Activity",
    "L5": "L5 Coherence",
    "L6": "L6 Price Structure",
}

POSITIVE_PHASES = frozenset(
    {
        "expansion",
        "early_expansion",
        "mid_expansion",
        "uptrend",
        "strong",
        "optimism",
        "euphoria",
        "greed",
        "redundant",
        "recovery",
        "liquidity_expansion",
        "growth_expansion",
    }
)

NEUTRAL_PHASES = frozenset(
    {
        "stable",
        "mixed",
        "slowdown",
        "neutral",
        "complacency",
        "late_cycle",
        "peak",
        "moderate",
        "sideways",
        "range",
    }
)

STRESS_PHASES = frozenset(
    {
        "fear",
        "contraction",
        "fragmented",
        "downtrend",
        "trough",
        "pessimism",
        "weak",
        "stress",
        "distress",
        "decline",
    }
)

DISSENT_LABELS: dict[str, str] = {
    "L1-L2": "Credit vs macro",
    "L1-L3": "Credit vs psychology",
    "L1-L4": "Credit vs business activity",
    "L1-L5": "Credit vs coherence",
    "L1-L6": "Credit vs price",
    "L2-L3": "Macro vs psychology",
    "L2-L4": "Macro vs business activity",
    "L2-L5": "Macro vs coherence",
    "L2-L6": "Macro vs price",
    "L3-L4": "Psychology vs business activity",
    "L3-L5": "Psychology vs coherence",
    "L3-L6": "Psychology vs price",
    "L4-L5": "Business activity vs coherence",
    "L4-L6": "Business activity vs price",
    "L5-L6": "Coherence vs price",
}


def phase_tone(phase: str | None) -> str:
    if not phase:
        return "default"
    key = phase.lower().replace(" ", "_")
    if key in POSITIVE_PHASES or any(p in key for p in ("expansion", "uptrend", "greed", "euphoria")):
        return "positive"
    if key in STRESS_PHASES or any(
        p in key for p in ("fear", "contraction", "fragment", "downtrend", "trough", "distress")
    ):
        return "stress"
    if key in NEUTRAL_PHASES or any(p in key for p in ("slowdown", "mixed", "stable", "neutral")):
        return "neutral"
    return "default"


def layer_summary(code: str, phase: str | None) -> str:
    if not phase:
        return "No phase recorded for this layer."
    phrase = _phase_phrase(code, phase)
    if not phrase:
        return f"Phase: {phase.replace('_', ' ')}."
    return phrase[0].upper() + phrase[1:] + "."


def dissent_label(pair: str) -> str:
    return DISSENT_LABELS.get(pair, pair.replace("-", " vs "))


def story_heading(snapshot_date: str, latest_date: str) -> str:
    if snapshot_date == latest_date:
        return "Today's Market Story"
    return f"Market Story — {snapshot_date}"


def format_narrative_brief(text: str) -> str:
    """Strip duplicate footer; keep section body for hero display."""
    lines: list[str] = []
    for line in text.splitlines():
        stripped = line.strip()
        if stripped == "Historical context only. Not a forecast. Not trading advice.":
            continue
        if stripped.startswith("Market-state intelligence"):
            continue
        lines.append(line)
    return "\n".join(lines).strip()


def coherence_percent(value: float | None) -> str:
    if value is None:
        return "n/a"
    return f"{value * 100:.0f}%"
