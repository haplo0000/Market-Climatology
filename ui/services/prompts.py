"""Investigation prompts — rule-based links."""

from __future__ import annotations

from umsm.atlas.narrative import NarrativeBundle
from umsm.atlas.timeline import format_timeline_section

from ui.schemas.dashboard import PromptView


def build_prompts(
    bundle: NarrativeBundle,
    snapshot_date: str,
    *,
    prev_trading_date: str | None = None,
) -> list[PromptView]:
    fp = bundle.fingerprint
    timeline = bundle.timeline
    rarity = bundle.rarity
    prev = prev_trading_date or snapshot_date
    prompts: list[PromptView] = [
        PromptView(
            label="Compare prior trading day",
            href=f"/date/{prev}",
            reason="See how the state changed session over session.",
        ),
        PromptView(
            label="View full timeline detail",
            href=f"/date/{snapshot_date}#timeline",
            reason="Peak years, decades, and burst structure.",
        ),
    ]

    if fp.dissent_signature:
        prompts.append(
            PromptView(
                label="Which layers oppose?",
                href=f"/date/{snapshot_date}#l5",
                reason="Review L5 coherence and dissent pairs.",
            )
        )

    for overlap in timeline.episode_overlaps:
        if overlap.days_in_window > 0:
            prompts.append(
                PromptView(
                    label=f"Episode {overlap.episode_id}: {overlap.name}",
                    href=f"/date/{snapshot_date}#episodes",
                    reason=f"{overlap.overlap_pct:.0f}% of cell occurrences overlap this window.",
                )
            )
            break

    if rarity.composite.classification in ("Uncommon", "Rare", "Very Rare"):
        prompts.append(
            PromptView(
                label="When did this state first appear?",
                href=f"/date/{snapshot_date}#timeline",
                reason=f"First seen {timeline.first_occurrence or 'n/a'}.",
            )
        )

    if bundle.analog_explanations:
        years = {int(exp.analog.snapshot_date[:4]) for exp in bundle.analog_explanations}
        if max(years) - min(years) >= 20:
            prompts.append(
                PromptView(
                    label="Why are analogs from distant decades?",
                    href=f"/date/{snapshot_date}#analogs",
                    reason="Composite cell match does not imply recent recurrence.",
                )
            )

    if fp.macro_staleness_class == "macro_stale":
        prompts.append(
            PromptView(
                label="Check evidence staleness",
                href=f"/date/{snapshot_date}#layers",
                reason="Macro layers may be forward-filled on the daily calendar.",
            )
        )

    return prompts[:6]
