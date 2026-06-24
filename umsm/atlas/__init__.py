"""Market State Atlas — retrospective snapshot similarity (Phase 4 A0–A3)."""

from umsm.atlas.core import (
    AtlasFingerprint,
    SimilarityBreakdown,
    fingerprint_from_snapshot,
    find_nearest,
    format_nearest_results,
    load_all_fingerprints,
    similarity_score,
)
from umsm.atlas.explain import (
    AnalogExplanation,
    explain_analog,
    format_explain_results,
    run_atlas_explain,
)
from umsm.atlas.rarity import (
    StateFrequencyIndex,
    StateRarityReport,
    format_rarity_report,
    run_atlas_rarity,
)
from umsm.atlas.timeline import (
    StateTimelineReport,
    build_timeline_report,
    format_timeline_report,
    run_atlas_timeline,
)
from umsm.atlas.narrative import (
    NarrativeBundle,
    collect_narrative_bundle,
    compose_narrative,
    run_atlas_narrative,
)

__all__ = [
    "AnalogExplanation",
    "AtlasFingerprint",
    "NarrativeBundle",
    "SimilarityBreakdown",
    "StateFrequencyIndex",
    "StateRarityReport",
    "StateTimelineReport",
    "build_timeline_report",
    "collect_narrative_bundle",
    "compose_narrative",
    "explain_analog",
    "fingerprint_from_snapshot",
    "find_nearest",
    "format_explain_results",
    "format_nearest_results",
    "format_rarity_report",
    "format_timeline_report",
    "load_all_fingerprints",
    "run_atlas_explain",
    "run_atlas_narrative",
    "run_atlas_rarity",
    "run_atlas_timeline",
    "similarity_score",
]