"""Trust banner rules — usage-review driven, no forecasts."""

from __future__ import annotations

from umsm.atlas.timeline import StateTimelineReport

from ui.schemas.dashboard import TrustBannerView

POSITIVE_L3 = frozenset({"optimism", "euphoria", "neutral"})


def evaluate_trust_banner(
    *,
    macro_staleness_class: str,
    l3_phase: str | None,
    timeline: StateTimelineReport,
    query_year: int,
    top_analog_years: list[int],
) -> TrustBannerView:
    messages: list[str] = []
    level = "ok"

    for overlap in timeline.episode_overlaps:
        if overlap.days_in_window <= 0 or overlap.overlap_pct < 40.0:
            continue
        if l3_phase in POSITIVE_L3:
            messages.append(
                "Sentiment label may lag fast-moving stress this week (monthly macro). "
                f"Read dissent and episode context ({overlap.episode_id})."
            )
            level = "alert"
            break

    if macro_staleness_class == "macro_stale":
        messages.append(
            "Macro layers (L2-L4) may reflect monthly releases forward-filled on the daily calendar."
        )
        if level != "alert":
            level = "caution"

    if top_analog_years and min(top_analog_years) < query_year - 10:
        messages.append(
            f"Closest structural matches include dates before {query_year - 10}. "
            "Use for shape, not recency."
        )
        if level == "ok":
            level = "caution"

    return TrustBannerView(level=level, messages=messages)
