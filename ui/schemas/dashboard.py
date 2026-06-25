"""Dashboard view models for UI and JSON API."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field
from typing import Any


@dataclass
class LayerView:
    code: str
    display_name: str
    phase: str | None
    confidence: float | None
    staleness_band: str
    staleness_label: str
    active: bool
    tone: str
    summary: str


@dataclass
class L5View:
    phase: str | None
    coherence: float | None
    coherence_bucket: str
    dissent_pairs: list[str]
    dissent_count: int


@dataclass
class RarityView:
    count: int
    corpus_total: int
    frequency_pct: float
    classification: str
    percentile: float


@dataclass
class TimelineView:
    first_occurrence: str | None
    last_occurrence: str | None
    peak_period: str
    decade_pattern: str
    rarity_drift: str
    longest_absence: int | None


@dataclass
class AnalogView:
    date: str
    similarity: float
    one_liner: str


@dataclass
class EpisodeView:
    episode_id: str
    name: str
    days_in_window: int
    overlap_pct: float


@dataclass
class TrustBannerView:
    level: str
    messages: list[str] = field(default_factory=list)


@dataclass
class PromptView:
    label: str
    href: str
    reason: str


@dataclass
class DashboardViewModel:
    snapshot_date: str
    snapshot_id: str
    regime: str
    regime_confidence: float | None
    latest_available_date: str
    min_date: str
    max_date: str
    layers: list[LayerView]
    l5: L5View
    narrative_text: str
    rarity: RarityView
    timeline: TimelineView
    analogs: list[AnalogView]
    analog_summary: str
    episodes: list[EpisodeView]
    episode_verdict: str
    trust: TrustBannerView
    prompts: list[PromptView]
    story_heading: str = "Today's Market Story"
    narrative_brief: str = ""
    footer_disclaimer: str = (
        "Historical context only. Not a forecast. Not trading advice. "
        "Market-state intelligence only — no alpha claims."
    )

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)
