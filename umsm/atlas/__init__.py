"""Market State Atlas — retrospective snapshot similarity (Phase 4 A0/A1/A2)."""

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

__all__ = [
    "AnalogExplanation",
    "AtlasFingerprint",
    "SimilarityBreakdown",
    "StateFrequencyIndex",
    "StateRarityReport",
    "explain_analog",
    "fingerprint_from_snapshot",
    "find_nearest",
    "format_explain_results",
    "format_nearest_results",
    "format_rarity_report",
    "load_all_fingerprints",
    "run_atlas_explain",
    "run_atlas_rarity",
    "similarity_score",
]