"""Pre-registered stress episodes for historical explainability (from Phase 2E WP3)."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class Episode:
    episode_id: str
    name: str
    anchors: tuple[str, ...]
    primary_date: str
    window_days: int
    narrative: str
    doc_path: str


EPISODES: tuple[Episode, ...] = (
    Episode(
        "E1",
        "GFC / Lehman",
        ("2008-09-15", "2008-10-10"),
        "2008-09-15",
        30,
        "Credit stress and macro weakness; systemic liquidity contraction.",
        "docs/episodes/E01_GFC_LEHMAN.md",
    ),
    Episode(
        "E2",
        "2011 US downgrade",
        ("2011-08-08",),
        "2011-08-08",
        30,
        "US sovereign downgrade; risk-off without sustained macro contraction.",
        "docs/episodes/E02_2011_DOWNGRADE.md",
    ),
    Episode(
        "E3",
        "2015 China/oil scare",
        ("2015-08-24",),
        "2015-08-24",
        30,
        "China devaluation and oil collapse; sentiment and activity split.",
        "docs/episodes/E03_2015_CHINA_OIL.md",
    ),
    Episode(
        "E4",
        "2018 Q4 Fed scare",
        ("2018-12-24",),
        "2018-12-24",
        30,
        "Fed tightening fears; price downtrend vs mixed macro labels.",
        "docs/episodes/E04_2018_FED_SCARE.md",
    ),
    Episode(
        "E5",
        "COVID crash",
        ("2020-03-16", "2020-03-23"),
        "2020-03-16",
        30,
        "Pandemic dislocation; monthly macro/sentiment lag on daily calendar.",
        "docs/episodes/E05_COVID_CRASH.md",
    ),
    Episode(
        "E6",
        "2022 inflation shock",
        ("2022-06-16",),
        "2022-06-16",
        60,
        "Inflation and tightening; L2 slowdown vs mixed price/activity.",
        "docs/episodes/E06_2022_INFLATION.md",
    ),
    Episode(
        "E7",
        "SVB / bank stress",
        ("2023-03-10",),
        "2023-03-10",
        14,
        "Regional bank stress; credit cycle signal vs range-bound price.",
        "docs/episodes/E07_SVB_2023.md",
    ),
    Episode(
        "E8",
        "Latest sanity (fear vs uptrend)",
        ("2026-06-24",),
        "2026-06-24",
        0,
        "Documented L3 fear vs L6 uptrend split; L5 fragmented.",
        "docs/episodes/E08_LATEST_SANITY.md",
    ),
)

_BY_ID: dict[str, Episode] = {e.episode_id: e for e in EPISODES}
_BY_DATE: dict[str, Episode] = {}
for ep in EPISODES:
    for d in ep.anchors:
        _BY_DATE[d] = ep
    _BY_DATE[ep.primary_date] = ep


def list_episodes() -> list[dict[str, Any]]:
    return [
        {
            "id": e.episode_id,
            "name": e.name,
            "primary_date": e.primary_date,
            "anchors": list(e.anchors),
            "window_days": e.window_days,
            "doc": e.doc_path,
        }
        for e in EPISODES
    ]


def resolve_episode(key: str) -> Episode | None:
    k = key.strip().upper()
    if k in _BY_ID:
        return _BY_ID[k]
    if key in _BY_DATE:
        return _BY_DATE[key]
    return None
