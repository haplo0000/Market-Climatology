"""Atlas A3 — state timeline through history (retrospective only)."""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Any

from umsm.atlas.core import AtlasFingerprint, fingerprint_from_snapshot, load_all_fingerprints
from umsm.atlas.rarity import (
    StateFrequencyIndex,
    _decade_label,
    classify_rarity,
    composite_cell_key,
)
from umsm.config import db_path
from umsm.db.connection import connect
from umsm.snapshot.composer import fetch_snapshot
from umsm.snapshot.episodes import EPISODES, Episode

BURST_GAP_TRADING_DAYS = 30
HISTOGRAM_MAX_WIDTH = 20
SPARSE_DATE_LIST_THRESHOLD = 40
RARITY_CLASS_ORDER = {
    "Very Rare": 1,
    "Rare": 2,
    "Uncommon": 3,
    "Common": 4,
    "Very Common": 5,
}


def _parse_date(value: str) -> datetime:
    return datetime.strptime(value, "%Y-%m-%d")


def _years_between(start: str, end: str) -> float:
    delta = _parse_date(end) - _parse_date(start)
    return delta.days / 365.25


def _date_in_range(date: str, start: str, end: str) -> bool:
    return start <= date <= end


def _episode_windows(episode: Episode) -> list[tuple[str, str]]:
    ranges: list[tuple[str, str]] = []
    seen_anchors: set[str] = set()
    for anchor in (*episode.anchors, episode.primary_date):
        if anchor in seen_anchors:
            continue
        seen_anchors.add(anchor)
        center = _parse_date(anchor)
        start = (center - timedelta(days=episode.window_days)).strftime("%Y-%m-%d")
        end = (center + timedelta(days=episode.window_days)).strftime("%Y-%m-%d")
        ranges.append((start, end))
    return ranges


def _dates_in_windows(dates: list[str], windows: list[tuple[str, str]]) -> list[str]:
    return [d for d in dates if any(_date_in_range(d, start, end) for start, end in windows)]


@dataclass(frozen=True)
class PeakFrequency:
    peak_year: str | None
    peak_year_count: int
    peak_year_share_pct: float
    peak_month: str | None
    peak_month_count: int


@dataclass(frozen=True)
class EpisodeOverlap:
    episode_id: str
    name: str
    days_in_window: int
    overlap_pct: float
    window_label: str
    episode_density_pct: float


@dataclass(frozen=True)
class DecadeBreakdown:
    decade: str
    count: int
    decade_corpus: int
    decade_rate_pct: float
    vs_corpus_rate: float


@dataclass(frozen=True)
class EraRarity:
    era_label: str
    era_count: int
    era_corpus: int
    era_frequency_pct: float
    era_class: str


@dataclass(frozen=True)
class BurstCluster:
    cluster_id: str
    start_date: str
    end_date: str
    days: int


@dataclass(frozen=True)
class StreakStats:
    longest_streak: int
    streak_count: int
    mean_streak_length: float
    longest_absence: int | None
    mean_gap: float | None
    current_streak: int
    days_since_last: int
    clusters: tuple[BurstCluster, ...]


@dataclass(frozen=True)
class StateTimelineReport:
    fingerprint: AtlasFingerprint
    corpus_total: int
    cell_count: int
    cell_frequency_pct: float
    composite_label: str
    first_occurrence: str | None
    last_occurrence: str | None
    span_years: float | None
    absent_years_before_first: float | None
    peak: PeakFrequency
    decades: tuple[DecadeBreakdown, ...]
    decade_pattern: str
    episode_overlaps: tuple[EpisodeOverlap, ...]
    episode_verdict: str
    era_rarities: tuple[EraRarity, ...]
    rarity_drift: str
    streaks: StreakStats
    yearly_counts: tuple[tuple[str, int], ...]
    occurrence_dates: tuple[str, ...]


def _compute_streaks(
    cell_dates: list[str],
    corpus_dates: list[str],
    date_to_idx: dict[str, int],
    query_date: str,
) -> StreakStats:
    if not cell_dates:
        return StreakStats(0, 0, 0.0, None, None, 0, 0, ())

    streaks: list[list[str]] = []
    current: list[str] = [cell_dates[0]]
    for prev, nxt in zip(cell_dates, cell_dates[1:]):
        if date_to_idx[nxt] - date_to_idx[prev] == 1:
            current.append(nxt)
        else:
            streaks.append(current)
            current = [nxt]
    streaks.append(current)

    longest_streak = max(len(s) for s in streaks)
    streak_count = len(streaks)
    mean_streak = len(cell_dates) / streak_count

    gaps: list[int] = []
    for prev, nxt in zip(cell_dates, cell_dates[1:]):
        gaps.append(date_to_idx[nxt] - date_to_idx[prev] - 1)
    longest_absence = max(gaps) if gaps else None
    mean_gap = sum(gaps) / len(gaps) if gaps else None

    current_streak = 0
    if query_date in date_to_idx:
        idx = date_to_idx[query_date]
        if query_date in cell_dates:
            current_streak = 1
            walk = idx - 1
            cell_set = set(cell_dates)
            while walk >= 0 and corpus_dates[walk] in cell_set:
                current_streak += 1
                walk -= 1

    days_since_last = 0
    if query_date in cell_dates:
        pos = cell_dates.index(query_date)
        if pos > 0:
            days_since_last = date_to_idx[query_date] - date_to_idx[cell_dates[pos - 1]] - 1

    clusters_raw: list[list[str]] = [list(streaks[0])]
    for prev_streak, nxt_streak in zip(streaks, streaks[1:]):
        gap = date_to_idx[nxt_streak[0]] - date_to_idx[prev_streak[-1]] - 1
        if gap >= BURST_GAP_TRADING_DAYS:
            clusters_raw.append(list(nxt_streak))
        else:
            clusters_raw[-1].extend(nxt_streak)
    clusters: list[BurstCluster] = []
    for idx, flat in enumerate(clusters_raw, start=1):
        clusters.append(
            BurstCluster(
                cluster_id=f"C{idx}",
                start_date=flat[0],
                end_date=flat[-1],
                days=len(flat),
            )
        )

    return StreakStats(
        longest_streak=longest_streak,
        streak_count=streak_count,
        mean_streak_length=mean_streak,
        longest_absence=longest_absence,
        mean_gap=mean_gap,
        current_streak=current_streak,
        days_since_last=days_since_last,
        clusters=tuple(clusters),
    )


def _peak_frequency(cell_dates: list[str], total: int) -> PeakFrequency:
    if not cell_dates:
        return PeakFrequency(None, 0, 0.0, None, 0)

    year_counts = Counter(d[:4] for d in cell_dates)
    peak_year, peak_year_count = year_counts.most_common(1)[0]
    peak_year_share = 100.0 * peak_year_count / total if total else 0.0

    month_counts = Counter(d[:7] for d in cell_dates)
    peak_month = None
    peak_month_count = 0
    for month, count in month_counts.most_common():
        if count >= 3:
            peak_month = month
            peak_month_count = count
            break

    return PeakFrequency(
        peak_year=peak_year,
        peak_year_count=peak_year_count,
        peak_year_share_pct=peak_year_share,
        peak_month=peak_month,
        peak_month_count=peak_month_count,
    )


def _decade_breakdowns(
    cell_dates: list[str],
    corpus_dates: list[str],
    full_rate: float,
) -> tuple[DecadeBreakdown, ...]:
    decade_corpus = Counter(_decade_label(d) for d in corpus_dates)
    decade_cell = Counter(_decade_label(d) for d in cell_dates)
    rows: list[DecadeBreakdown] = []
    for decade in sorted(set(decade_corpus) | set(decade_cell)):
        count = decade_cell.get(decade, 0)
        corpus_n = decade_corpus.get(decade, 0)
        rate = 100.0 * count / corpus_n if corpus_n else 0.0
        vs_avg = rate / full_rate if full_rate > 0 else 0.0
        rows.append(
            DecadeBreakdown(
                decade=decade,
                count=count,
                decade_corpus=corpus_n,
                decade_rate_pct=rate,
                vs_corpus_rate=vs_avg,
            )
        )
    return tuple(rows)


def _decade_pattern(
    decades: tuple[DecadeBreakdown, ...],
    cell_dates: list[str],
    first_occurrence: str | None,
) -> str:
    if not cell_dates:
        return "absent"
    total = len(cell_dates)
    max_decade = max(decades, key=lambda row: row.count)
    if max_decade.count >= 0.7 * total:
        if first_occurrence and _decade_label(first_occurrence) == max_decade.decade and (
            max_decade.count >= 0.8 * total
        ):
            return "Emerging"
        return "Decade-concentrated"
    if all(row.count <= 0.5 * total for row in decades if row.count > 0):
        return "Multi-decade"
    return "Mixed"


def _episode_overlaps(cell_dates: list[str], corpus_dates: list[str]) -> tuple[EpisodeOverlap, ...]:
    total = len(cell_dates) or 1
    rows: list[EpisodeOverlap] = []
    for episode in EPISODES:
        windows = _episode_windows(episode)
        in_window = _dates_in_windows(cell_dates, windows)
        window_corpus = _dates_in_windows(corpus_dates, windows)
        density = 100.0 * len(in_window) / len(window_corpus) if window_corpus else 0.0
        window_label = " | ".join(f"{start}..{end}" for start, end in windows)
        rows.append(
            EpisodeOverlap(
                episode_id=episode.episode_id,
                name=episode.name,
                days_in_window=len(in_window),
                overlap_pct=100.0 * len(in_window) / total,
                window_label=window_label,
                episode_density_pct=density,
            )
        )
    rows.sort(key=lambda row: row.days_in_window, reverse=True)
    return tuple(rows)


def _episode_verdict(overlaps: tuple[EpisodeOverlap, ...]) -> str:
    if not overlaps:
        return "Episode-scattered"
    if any(row.overlap_pct >= 40.0 for row in overlaps):
        return "Episode-clustered"
    strong = [row for row in overlaps if row.overlap_pct >= 25.0]
    if len(strong) >= 2:
        return "Multi-episode"
    if all(row.overlap_pct < 10.0 for row in overlaps):
        return "Episode-scattered"
    return "Partial-episode overlap"


def _era_rarity(
    label: str,
    cell_dates: list[str],
    corpus_dates: list[str],
    *,
    start: str | None = None,
    end: str | None = None,
) -> EraRarity:
    era_corpus = [d for d in corpus_dates if (start is None or d >= start) and (end is None or d <= end)]
    era_cell = [d for d in cell_dates if d in set(era_corpus)]
    corpus_n = len(era_corpus)
    count = len(era_cell)
    freq = 100.0 * count / corpus_n if corpus_n else 0.0
    era_class = classify_rarity(freq) if corpus_n else "absent"
    return EraRarity(label, count, corpus_n, freq, era_class)


def _rarity_drift(
    eras: tuple[EraRarity, ...],
    first_occurrence: str | None,
    cell_dates: list[str],
    corpus_dates: list[str],
) -> str:
    if not first_occurrence or not corpus_dates:
        return "Unknown"
    pre_first_end = (_parse_date(first_occurrence) - timedelta(days=1)).strftime("%Y-%m-%d")
    pre_first = _era_rarity("pre-first", cell_dates, corpus_dates, end=pre_first_end)
    post_first = next((e for e in eras if e.era_label == "post-first"), None)
    if pre_first.era_count == 0 and post_first and post_first.era_count > 0:
        return "Emerging"
    if post_first is None:
        return "Unknown"
    pre_ord = RARITY_CLASS_ORDER.get(pre_first.era_class, 0)
    post_ord = RARITY_CLASS_ORDER.get(post_first.era_class, 0)
    if post_ord > pre_ord:
        return "Increasing"
    if post_ord < pre_ord:
        return "Decreasing"
    return "Stable"


def build_timeline_report(
    fp: AtlasFingerprint,
    index: StateFrequencyIndex,
    corpus: list[AtlasFingerprint],
) -> StateTimelineReport:
    cell = composite_cell_key(fp)
    cell_dates = list(index.dates_by_cell.get(cell, []))
    corpus_dates = sorted(item.snapshot_date for item in corpus)
    date_to_idx = {d: i for i, d in enumerate(corpus_dates)}
    total = len(cell_dates)
    full_rate = 100.0 * total / index.corpus_total if index.corpus_total else 0.0

    first = cell_dates[0] if cell_dates else None
    last = cell_dates[-1] if cell_dates else None
    corpus_start = corpus_dates[0] if corpus_dates else None

    span_years = _years_between(first, fp.snapshot_date) if first else None
    absent_before = _years_between(corpus_start, first) if first and corpus_start and first > corpus_start else None

    peak = _peak_frequency(cell_dates, total)
    decades = _decade_breakdowns(cell_dates, corpus_dates, full_rate)
    decade_pattern = _decade_pattern(decades, cell_dates, first)
    episode_overlaps = _episode_overlaps(cell_dates, corpus_dates)
    episode_verdict = _episode_verdict(episode_overlaps)

    midpoint = corpus_dates[len(corpus_dates) // 2]
    trailing_start = (_parse_date(fp.snapshot_date) - timedelta(days=5 * 365)).strftime("%Y-%m-%d")
    eras = (
        _era_rarity("full corpus", cell_dates, corpus_dates),
        _era_rarity("pre-query half", cell_dates, corpus_dates, end=midpoint),
        _era_rarity("post-first", cell_dates, corpus_dates, start=first, end=fp.snapshot_date)
        if first
        else _era_rarity("post-first", [], corpus_dates),
        _era_rarity(
            "trailing 5 years",
            cell_dates,
            corpus_dates,
            start=trailing_start,
            end=fp.snapshot_date,
        ),
    )
    rarity_drift = _rarity_drift(eras, first, cell_dates, corpus_dates)

    streaks = _compute_streaks(cell_dates, corpus_dates, date_to_idx, fp.snapshot_date)
    yearly = tuple(sorted(Counter(d[:4] for d in cell_dates).items()))

    dissent_display = fp.dissent_summary()
    composite_label = (
        f"regime={fp.regime} | {fp.phase_tuple_label()} | "
        f"L5={fp.l5_phase or 'n/a'} | dissent={dissent_display}"
    )

    return StateTimelineReport(
        fingerprint=fp,
        corpus_total=index.corpus_total,
        cell_count=total,
        cell_frequency_pct=full_rate,
        composite_label=composite_label,
        first_occurrence=first,
        last_occurrence=last,
        span_years=span_years,
        absent_years_before_first=absent_before,
        peak=peak,
        decades=decades,
        decade_pattern=decade_pattern,
        episode_overlaps=episode_overlaps,
        episode_verdict=episode_verdict,
        era_rarities=eras,
        rarity_drift=rarity_drift,
        streaks=streaks,
        yearly_counts=yearly,
        occurrence_dates=tuple(cell_dates),
    )


def _yearly_histogram(yearly_counts: tuple[tuple[str, int], ...]) -> list[str]:
    if not yearly_counts:
        return ["    (none)"]
    max_count = max(count for _, count in yearly_counts)
    lines: list[str] = []
    for year, count in yearly_counts:
        width = int(round(count / max_count * HISTOGRAM_MAX_WIDTH)) if max_count else 0
        bar = "|" + ("#" * width) + "|"
        lines.append(f"    {year}  {bar} {count}")
    return lines


def format_timeline_section(report: StateTimelineReport) -> list[str]:
    peak = report.peak
    lines = [
        "Query state timeline (composite cell):",
        f"  first:      {report.first_occurrence or 'n/a'}",
        f"  last:       {report.last_occurrence or 'n/a'}",
        f"  peak year:  {peak.peak_year or 'n/a'} ({peak.peak_year_count} days)",
        f"  episodes:   {report.episode_verdict}",
        f"  decades:    {report.decade_pattern}",
        f"  longest absence: {report.streaks.longest_absence if report.streaks.longest_absence is not None else 'n/a'} td",
        f"  rarity drift: {report.rarity_drift}",
        "  hint:       umsm atlas timeline-date "
        f"{report.fingerprint.snapshot_date}",
        "",
    ]
    return lines


def format_timeline_report(report: StateTimelineReport) -> str:
    fp = report.fingerprint
    lines = [
        "UMSM Market State Atlas (A3) - state timeline",
        "Historical distribution only. Not a forecast. Not trading advice.",
        "Note: long streaks may reflect unchanged monthly macro labels on the daily calendar.",
        "",
        f"Query date:     {fp.snapshot_date}",
        f"Composite cell: {report.composite_label}",
        f"Total matches:  {report.cell_count} / {report.corpus_total} corpus days "
        f"({report.cell_frequency_pct:.3f}%)",
        "",
        "Occurrence bounds:",
        f"  First occurrence:    {report.first_occurrence or 'n/a'}",
        f"  Last occurrence:     {report.last_occurrence or 'n/a'}",
    ]
    if report.span_years is not None:
        lines.append(f"  Span to query:         {report.span_years:.1f} years")
    if report.absent_years_before_first is not None:
        lines.append(f"  Absent before first:   {report.absent_years_before_first:.1f} years of corpus")
    lines.append("")
    lines.append("Peak frequency:")
    if report.peak.peak_year:
        lines.append(
            f"  Peak year:   {report.peak.peak_year}  "
            f"({report.peak.peak_year_count} days, {report.peak.peak_year_share_pct:.0f}% of cell)"
        )
    else:
        lines.append("  Peak year:   n/a")
    if report.peak.peak_month:
        lines.append(
            f"  Peak month:  {report.peak.peak_month}  ({report.peak.peak_month_count} days)"
        )
    else:
        lines.append("  Peak month:  n/a")
    lines.append("")
    lines.append(f"Decade breakdown ({report.decade_pattern}):")
    lines.append("  Decade    Count   Rate(% of decade)   vs corpus avg")
    for row in report.decades:
        lines.append(
            f"  {row.decade:6}  {row.count:5}   {row.decade_rate_pct:8.2f}%           "
            f"{row.vs_corpus_rate:.2f}x"
        )
    lines.append("")
    lines.append(f"Episode overlap ({report.episode_verdict}):")
    for row in report.episode_overlaps:
        if row.days_in_window == 0:
            continue
        lines.append(
            f"  {row.episode_id} {row.name:16}  {row.days_in_window:3} days  "
            f"({row.overlap_pct:.0f}% of cell)  {row.window_label}"
        )
    if not any(row.days_in_window for row in report.episode_overlaps):
        lines.append("  (no episode window overlap)")
    lines.append("")
    lines.append(f"Rarity through time ({report.rarity_drift}):")
    for era in report.era_rarities:
        lines.append(
            f"  {era.era_label:18}  {era.era_count:4} / {era.era_corpus:5}  "
            f"{era.era_frequency_pct:6.3f}%  {era.era_class}"
        )
    lines.append("")
    lines.append("Bursts and droughts:")
    s = report.streaks
    lines.append(f"  Longest streak:      {s.longest_streak} days")
    lines.append(
        f"  Longest absence:     {s.longest_absence if s.longest_absence is not None else 'n/a'} trading days"
    )
    lines.append(f"  Streak count:        {s.streak_count}")
    lines.append(f"  Mean streak length:  {s.mean_streak_length:.1f} days")
    if s.mean_gap is not None:
        lines.append(f"  Mean gap:            {s.mean_gap:.1f} trading days")
    lines.append(f"  Current streak:      {s.current_streak} days (through query)")
    lines.append(f"  Days since prior:    {s.days_since_last} trading days")
    if s.clusters:
        lines.append(f"  Burst clusters:      {len(s.clusters)}")
        for cluster in s.clusters:
            lines.append(
                f"    {cluster.cluster_id}: {cluster.start_date} .. {cluster.end_date}  "
                f"({cluster.days} days)"
            )
    lines.append("")
    lines.append("Occurrence timeline:")
    if report.cell_count <= SPARSE_DATE_LIST_THRESHOLD:
        lines.append(f"  Dates ({report.cell_count}): {', '.join(report.occurrence_dates)}")
        lines.append("")
    lines.extend(_yearly_histogram(report.yearly_counts))
    lines.append("")
    lines.append(f"Hint: umsm atlas timeline-date {fp.snapshot_date}")
    return "\n".join(lines).rstrip()


def run_atlas_timeline(snapshot_date: str | None = None) -> str:
    conn = connect(db_path())
    try:
        count = conn.execute("SELECT COUNT(*) FROM system_snapshots").fetchone()[0]
        if count == 0:
            raise RuntimeError("No snapshots found. Run: python -m umsm snapshot build")

        if snapshot_date:
            snapshot = fetch_snapshot(conn, snapshot_date)
            if snapshot is None:
                raise RuntimeError(f"No snapshot for date: {snapshot_date}")
        else:
            snapshot = fetch_snapshot(conn, None)
            if snapshot is None:
                raise RuntimeError("No snapshots found. Run: python -m umsm snapshot build")

        query = fingerprint_from_snapshot(snapshot)
        corpus = load_all_fingerprints(conn)
        index = StateFrequencyIndex.build(corpus)
        report = build_timeline_report(query, index, corpus)
        return format_timeline_report(report)
    finally:
        conn.close()
