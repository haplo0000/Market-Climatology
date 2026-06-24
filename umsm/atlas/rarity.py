"""Atlas A2 — state frequency and rarity (retrospective only)."""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from typing import Any

from umsm.atlas.core import AtlasFingerprint, fingerprint_from_snapshot, load_all_fingerprints
from umsm.config import db_path
from umsm.db.connection import connect
from umsm.snapshot.composer import fetch_snapshot


def phase_tuple_key(fp: AtlasFingerprint) -> tuple[tuple[str, str | None], ...]:
    return fp.phases


def dissent_signature_key(fp: AtlasFingerprint) -> frozenset[str]:
    return fp.dissent_signature


def composite_cell_key(fp: AtlasFingerprint) -> tuple[Any, ...]:
    return (fp.regime, fp.phases, fp.l5_phase, fp.dissent_signature)


def _decade_label(snapshot_date: str) -> str:
    year = int(snapshot_date[:4])
    decade = (year // 10) * 10
    return f"{decade}s"


def classify_rarity(frequency_pct: float) -> str:
    """Map corpus-day share to five pre-registered labels (docs/PHASE_4_MARKET_STATE_ATLAS_PLAN.md)."""
    if frequency_pct >= 2.0:
        return "Very Common"
    if frequency_pct >= 0.5:
        return "Common"
    if frequency_pct >= 0.1:
        return "Uncommon"
    if frequency_pct >= 0.05:
        return "Rare"
    return "Very Rare"


def percentile_rank(frequency_pct: float) -> float:
    """Higher rank = rarer (fewer corpus days share this state)."""
    return max(0.0, min(100.0, 100.0 - frequency_pct))


@dataclass(frozen=True)
class DimensionFrequency:
    label: str
    key_display: str
    count: int
    frequency_pct: float
    percentile_rank: float
    classification: str


@dataclass(frozen=True)
class StateRarityReport:
    fingerprint: AtlasFingerprint
    corpus_total: int
    composite: DimensionFrequency
    regime: DimensionFrequency
    phase_tuple: DimensionFrequency
    l5_phase: DimensionFrequency
    dissent_signature: DimensionFrequency
    first_occurrence: str | None
    most_recent_occurrence: str | None
    decade_counts: tuple[tuple[str, int], ...]


@dataclass
class StateFrequencyIndex:
    corpus_total: int
    regime_counts: Counter[str]
    phase_tuple_counts: Counter[tuple[tuple[str, str | None], ...]]
    l5_counts: Counter[str | None]
    dissent_counts: Counter[frozenset[str]]
    cell_counts: Counter[tuple[Any, ...]]
    dates_by_cell: dict[tuple[Any, ...], list[str]]

    @classmethod
    def build(cls, corpus: list[AtlasFingerprint]) -> StateFrequencyIndex:
        regime_counts: Counter[str] = Counter()
        phase_tuple_counts: Counter[tuple[tuple[str, str | None], ...]] = Counter()
        l5_counts: Counter[str | None] = Counter()
        dissent_counts: Counter[frozenset[str]] = Counter()
        cell_counts: Counter[tuple[Any, ...]] = Counter()
        dates_by_cell: dict[tuple[Any, ...], list[str]] = {}

        for fp in corpus:
            regime_counts[fp.regime] += 1
            phase_tuple_counts[phase_tuple_key(fp)] += 1
            l5_counts[fp.l5_phase] += 1
            dissent_counts[dissent_signature_key(fp)] += 1
            cell = composite_cell_key(fp)
            cell_counts[cell] += 1
            dates_by_cell.setdefault(cell, []).append(fp.snapshot_date)

        for dates in dates_by_cell.values():
            dates.sort()

        return cls(
            corpus_total=len(corpus),
            regime_counts=regime_counts,
            phase_tuple_counts=phase_tuple_counts,
            l5_counts=l5_counts,
            dissent_counts=dissent_counts,
            cell_counts=cell_counts,
            dates_by_cell=dates_by_cell,
        )

    def _dimension(
        self,
        *,
        label: str,
        key_display: str,
        count: int,
    ) -> DimensionFrequency:
        total = self.corpus_total or 1
        frequency_pct = 100.0 * count / total
        return DimensionFrequency(
            label=label,
            key_display=key_display,
            count=count,
            frequency_pct=frequency_pct,
            percentile_rank=percentile_rank(frequency_pct),
            classification=classify_rarity(frequency_pct),
        )

    def report_for(self, fp: AtlasFingerprint) -> StateRarityReport:
        cell = composite_cell_key(fp)
        cell_dates = self.dates_by_cell.get(cell, [])
        decade_counter: Counter[str] = Counter()
        for date in cell_dates:
            decade_counter[_decade_label(date)] += 1

        dissent_display = fp.dissent_summary()
        return StateRarityReport(
            fingerprint=fp,
            corpus_total=self.corpus_total,
            composite=self._dimension(
                label="composite cell",
                key_display=(
                    f"regime={fp.regime} | {fp.phase_tuple_label()} | "
                    f"L5={fp.l5_phase or 'n/a'} | dissent={dissent_display}"
                ),
                count=self.cell_counts.get(cell, 0),
            ),
            regime=self._dimension(
                label="regime",
                key_display=fp.regime,
                count=self.regime_counts.get(fp.regime, 0),
            ),
            phase_tuple=self._dimension(
                label="phase tuple",
                key_display=fp.phase_tuple_label(),
                count=self.phase_tuple_counts.get(phase_tuple_key(fp), 0),
            ),
            l5_phase=self._dimension(
                label="L5 phase",
                key_display=fp.l5_phase or "n/a",
                count=self.l5_counts.get(fp.l5_phase, 0),
            ),
            dissent_signature=self._dimension(
                label="dissent signature",
                key_display=dissent_display,
                count=self.dissent_counts.get(dissent_signature_key(fp), 0),
            ),
            first_occurrence=cell_dates[0] if cell_dates else None,
            most_recent_occurrence=cell_dates[-1] if cell_dates else None,
            decade_counts=tuple(sorted(decade_counter.items())),
        )


def _format_dimension(dim: DimensionFrequency) -> list[str]:
    return [
        f"    {dim.label}:",
        f"      key:        {dim.key_display}",
        f"      count:      {dim.count} / corpus",
        f"      frequency:  {dim.frequency_pct:.3f}% of corpus days",
        f"      percentile: {dim.percentile_rank:.2f} (rarer than this % of days)",
        f"      class:      {dim.classification}",
    ]


def format_rarity_report(report: StateRarityReport) -> str:
    fp = report.fingerprint
    lines = [
        "UMSM Market State Atlas (A2) - state frequency and rarity",
        "Descriptive corpus statistics only. Not a forecast. Not trading advice.",
        "",
        f"Query date:  {fp.snapshot_date}",
        f"Corpus:      {report.corpus_total} snapshot days",
        "",
        "Primary state (composite cell):",
        *_format_dimension(report.composite),
        "",
        "Occurrence timeline (composite cell):",
        f"    first:        {report.first_occurrence or 'n/a'}",
        f"    most recent:  {report.most_recent_occurrence or 'n/a'}",
        "",
        "Count by decade (composite cell):",
    ]
    if report.decade_counts:
        for decade, count in report.decade_counts:
            lines.append(f"    {decade}:  {count}")
    else:
        lines.append("    (none)")
    lines.append("")
    lines.append("Dimension breakdown:")
    for dim in (report.regime, report.phase_tuple, report.l5_phase, report.dissent_signature):
        lines.extend(_format_dimension(dim))
        lines.append("")
    lines.append(f"Hint: umsm atlas timeline-date {fp.snapshot_date}")
    return "\n".join(lines).rstrip()


def format_rarity_section(report: StateRarityReport) -> list[str]:
    """Compact rarity block for atlas explain output."""
    comp = report.composite
    lines = [
        "Query state rarity (composite cell):",
        f"  count:      {comp.count} / {report.corpus_total} corpus days "
        f"({comp.frequency_pct:.3f}%)",
        f"  percentile: {comp.percentile_rank:.2f}  class: {comp.classification}",
        f"  first:      {report.first_occurrence or 'n/a'}",
        f"  recent:     {report.most_recent_occurrence or 'n/a'}",
        "  by decade:  "
        + (
            ", ".join(f"{decade}={count}" for decade, count in report.decade_counts)
            if report.decade_counts
            else "(none)"
        ),
        "  breakdown:",
        f"    regime:   {report.regime.count} ({report.regime.classification})",
        f"    phases:   {report.phase_tuple.count} ({report.phase_tuple.classification})",
        f"    L5:       {report.l5_phase.count} ({report.l5_phase.classification})",
        f"    dissent:  {report.dissent_signature.count} ({report.dissent_signature.classification})",
        "",
    ]
    return lines


def run_atlas_rarity(snapshot_date: str | None = None) -> str:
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
        return format_rarity_report(index.report_for(query))
    finally:
        conn.close()
