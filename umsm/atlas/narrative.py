"""Atlas A4 — rule-based market-state narrative (no ML, retrospective only)."""

from __future__ import annotations

from dataclasses import dataclass

from umsm.atlas.core import TOP_K, AtlasFingerprint, find_nearest, fingerprint_from_snapshot, load_all_fingerprints
from umsm.atlas.explain import AnalogExplanation, explain_analog
from umsm.atlas.rarity import StateFrequencyIndex, StateRarityReport
from umsm.atlas.timeline import StateTimelineReport, build_timeline_report
from umsm.config import db_path
from umsm.db.connection import connect
from umsm.snapshot.composer import fetch_snapshot

FOOTER = "Historical context only. Not a forecast. Not trading advice."
ABSENT_YEARS_THRESHOLD = 5.0
DROUGHT_TRADING_DAYS_THRESHOLD = 500
ANALOG_TOP_K = 3

REGIME_LABELS = {
    "liquidity_expansion": "liquidity expansion",
    "liquidity_contraction": "liquidity contraction",
    "growth_expansion": "growth expansion",
    "growth_contraction": "growth contraction",
    "dislocation": "dislocation",
}

PHASE_PHRASES: dict[tuple[str, str], str] = {
    ("L1", "expansion"): "credit expansion",
    ("L1", "contraction"): "credit contraction",
    ("L1", "late_cycle"): "late-cycle credit",
    ("L2", "expansion"): "expanding macro",
    ("L2", "slowdown"): "macro slowdown",
    ("L2", "contraction"): "macro contraction",
    ("L3", "fear"): "elevated fear",
    ("L3", "caution"): "cautious sentiment",
    ("L3", "neutral"): "neutral sentiment",
    ("L3", "optimism"): "optimistic sentiment",
    ("L3", "euphoria"): "euphoric sentiment",
    ("L4", "deteriorating"): "deteriorating activity",
    ("L4", "weak"): "weak activity",
    ("L4", "stable"): "stable activity",
    ("L4", "strong"): "strong activity",
    ("L4", "exceptional"): "exceptional activity",
    ("L6", "uptrend"): "uptrending price",
    ("L6", "downtrend"): "downtrending price",
    ("L6", "range"): "range-bound price",
}


def _phase_phrase(layer_code: str, phase: str | None) -> str:
    if phase is None:
        return f"{layer_code} unknown"
    return PHASE_PHRASES.get((layer_code, phase), f"{layer_code} {phase}")


def _regime_label(regime: str) -> str:
    return REGIME_LABELS.get(regime, regime.replace("_", " "))


def _dissent_summary_sentence(fp: AtlasFingerprint) -> str:
    pairs = fp.dissent_signature
    if not pairs:
        return "Layers read without registered polarity opposition."
    if pairs == frozenset({"L3-L6"}):
        return "Sentiment and price disagree (L3-L6 dissent)."
    if len(pairs) >= 2:
        return f"Multiple layer pairs oppose: {fp.dissent_summary()}."
    return f"Registered polarity dissent on {fp.dissent_summary()}."


def _decade_pattern_sentence(report: StateTimelineReport) -> str:
    pattern = report.decade_pattern
    if pattern == "Emerging":
        decades = [row.decade for row in report.decades if row.count > 0]
        decade = decades[-1] if decades else "recent"
        return f"It is essentially a recent configuration, concentrated in the {decade}."
    if pattern == "Decade-concentrated":
        top = max(report.decades, key=lambda row: row.count)
        share = 100.0 * top.count / report.cell_count if report.cell_count else 0.0
        return f"Occurrences cluster in the {top.decade} ({share:.0f}% of hits)."
    if pattern == "Multi-decade":
        return "Occurrences span multiple decades without a single dominant period."
    if pattern == "absent":
        return "This state has no recorded occurrences in the corpus."
    active = [f"{row.decade} ({row.count})" for row in report.decades if row.count > 0]
    return f"Occurrences appear in {', '.join(active)} with no single dominant decade."


def _rarity_drift_sentence(drift: str) -> str:
    return {
        "Emerging": "Frequency has increased materially in the post-first era vs earlier corpus.",
        "Increasing": "This state has become more common in recent history.",
        "Decreasing": "This state has become less common in recent history.",
        "Stable": "Historical frequency has been stable across eras.",
    }.get(drift, "Historical frequency varies across corpus eras.")


def _peak_period_label(report: StateTimelineReport) -> str:
    peak = report.peak
    if peak.peak_month:
        return f"{peak.peak_month} ({peak.peak_month_count} days)"
    if peak.peak_year:
        return f"{peak.peak_year} ({peak.peak_year_count} days, {peak.peak_year_share_pct:.0f}% of cell)"
    return "n/a"


def _analog_one_liner(query: AtlasFingerprint, explanation: AnalogExplanation) -> str:
    analog = explanation.analog
    score = explanation.breakdown.total
    all_phases_match = all(layer.match for layer in explanation.layer_matches)
    dissent_match = (
        explanation.dissent.query_only == frozenset()
        and explanation.dissent.analog_only == frozenset()
    )

    if (
        explanation.regime_match
        and explanation.l5_match
        and all_phases_match
        and dissent_match
    ):
        return (
            f"Historical twin with matching regime, phases, L5, and dissent "
            f"(similarity {score:.2f})."
        )

    if all_phases_match and not dissent_match:
        return (
            f"Shares the phase tuple but dissent differs "
            f"(similarity {score:.2f}); interpret as a weaker structural match."
        )

    mismatched = [layer.layer_code for layer in explanation.layer_matches if not layer.match]
    details: list[str] = []
    if not explanation.regime_match:
        details.append(f"regime {analog.regime}")
    if mismatched:
        details.append(f"phase mismatch on {', '.join(mismatched)}")
    if not explanation.l5_match:
        details.append(f"L5 {analog.l5_phase or 'n/a'}")
    detail_text = "; ".join(details) if details else "partial state overlap"
    return f"Closest match on similarity {score:.2f} with {detail_text}."


def _analog_characterization(
    query: AtlasFingerprint,
    explanations: list[AnalogExplanation],
) -> str:
    if not explanations:
        return "No historical analogs found in the corpus."
    dates = [exp.analog.snapshot_date for exp in explanations]
    years = {d[:4] for d in dates}
    if len(years) == 1:
        return f"All listed analogs fall in {next(iter(years))} - a tight cluster."

    year_nums = [int(d[:4]) for d in dates]
    span = max(year_nums) - min(year_nums)
    if span >= 20:
        return f"Matches span {span} years of history."

    top = explanations[0]
    if (
        top.dissent.query_only == frozenset()
        and top.dissent.analog_only == frozenset()
    ):
        return "Top match shares the same dissent structure."

    phase_match = all(layer.match for layer in top.layer_matches)
    dissent_diff = top.dissent.query_only or top.dissent.analog_only
    if phase_match and dissent_diff:
        return "Top match shares phases but dissent differs - interpret with caution."

    return "Analogs span multiple periods with varying layer agreement."


def _episode_context_lines(report: StateTimelineReport) -> tuple[str, str, list[str]]:
    overlaps = [row for row in report.episode_overlaps if row.days_in_window > 0]
    prose: list[str] = []
    if report.episode_verdict == "Episode-clustered" and overlaps:
        top = overlaps[0]
        strongest = (
            f"{top.episode_id} {top.name} - {top.days_in_window} days "
            f"({top.overlap_pct:.0f}% of cell occurrences)"
        )
        assessment = f"Episode-clustered ({report.episode_verdict})."
        prose.append(
            f"{top.overlap_pct:.0f}% of occurrences fall inside the {top.episode_id} "
            f"({top.name}) episode window - a stress-episode cluster, not a forecast."
        )
    elif overlaps:
        top = overlaps[0]
        strongest = (
            f"{top.episode_id} {top.name} - {top.days_in_window} days "
            f"({top.overlap_pct:.0f}% of cell)"
        )
        assessment = f"{report.episode_verdict}."
        prose.append(
            f"Largest episode overlap is {top.episode_id} ({top.name}) at "
            f"{top.overlap_pct:.0f}% of occurrences."
        )
    else:
        strongest = "none"
        assessment = f"{report.episode_verdict}."
        prose.append(
            f"Occurrences are not concentrated around pre-registered stress episodes "
            f"({report.episode_verdict})."
        )

    absence = report.streaks.longest_absence
    if absence is not None and absence > DROUGHT_TRADING_DAYS_THRESHOLD:
        prose.append(
            f"The longest gap between occurrences is {absence} trading days - "
            "this state can go long periods without appearing."
        )
    return strongest, assessment, prose


@dataclass(frozen=True)
class NarrativeBundle:
    fingerprint: AtlasFingerprint
    rarity: StateRarityReport
    timeline: StateTimelineReport
    analog_explanations: tuple[AnalogExplanation, ...]


def collect_narrative_bundle(
    query: AtlasFingerprint,
    index: StateFrequencyIndex,
    corpus: list[AtlasFingerprint],
) -> NarrativeBundle:
    rarity = index.report_for(query)
    timeline = build_timeline_report(query, index, corpus)
    matches = find_nearest(query, corpus, k=ANALOG_TOP_K, exclude_date=query.snapshot_date)
    explanations = tuple(explain_analog(query, match.fingerprint) for match in matches)
    return NarrativeBundle(
        fingerprint=query,
        rarity=rarity,
        timeline=timeline,
        analog_explanations=explanations,
    )


def compose_narrative(bundle: NarrativeBundle) -> str:
    fp = bundle.fingerprint
    rarity = bundle.rarity
    timeline = bundle.timeline
    comp = rarity.composite
    phases = fp.phase_dict()

    lines = [
        "UMSM Market State Atlas (A4) - market-state narrative",
        "",
        "A. State Summary",
        f"Regime:          {_regime_label(fp.regime)}",
        f"L1:              {phases.get('L1') or 'n/a'} ({_phase_phrase('L1', phases.get('L1'))})",
        f"L2:              {phases.get('L2') or 'n/a'} ({_phase_phrase('L2', phases.get('L2'))})",
        f"L3:              {phases.get('L3') or 'n/a'} ({_phase_phrase('L3', phases.get('L3'))})",
        f"L4:              {phases.get('L4') or 'n/a'} ({_phase_phrase('L4', phases.get('L4'))})",
        f"L6:              {phases.get('L6') or 'n/a'} ({_phase_phrase('L6', phases.get('L6'))})",
        f"L5 phase:        {fp.l5_phase or 'n/a'} (coherence {fp.coherence_bucket})",
        f"Dissent:         {fp.dissent_summary()}",
        "",
        (
            f"On {fp.snapshot_date}, UMSM reads {_regime_label(fp.regime)}: "
            f"{_phase_phrase('L1', phases.get('L1'))}, "
            f"{_phase_phrase('L2', phases.get('L2'))}, "
            f"{_phase_phrase('L3', phases.get('L3'))}, "
            f"{_phase_phrase('L4', phases.get('L4'))}, and "
            f"{_phase_phrase('L6', phases.get('L6'))}. "
            f"L5 is {fp.l5_phase or 'n/a'} (coherence {fp.coherence_bucket}). "
            f"{_dissent_summary_sentence(fp)}"
        ),
    ]
    if fp.macro_staleness_class == "macro_stale":
        lines.append(
            "Macro layers (L2-L4) may reflect monthly releases forward-filled on the daily calendar."
        )
    lines.extend(["", "B. Historical Context"])
    lines.append(f"Frequency:              {comp.count} / {rarity.corpus_total} days ({comp.frequency_pct:.3f}%)")
    lines.append(f"Rarity class:           {comp.classification}")
    lines.append(f"First occurrence:       {timeline.first_occurrence or 'n/a'}")
    lines.append(f"Peak period:            {_peak_period_label(timeline)}")
    lines.append(f"Timeline classification: {timeline.decade_pattern} (rarity drift: {timeline.rarity_drift})")
    lines.append("")

    absent_clause = ""
    if (
        timeline.absent_years_before_first is not None
        and timeline.absent_years_before_first > ABSENT_YEARS_THRESHOLD
    ):
        absent_clause = (
            f" - absent for the first {timeline.absent_years_before_first:.1f} years of the corpus"
        )

    lines.append(
        f"This exact state combination occurred {comp.count} times "
        f"({comp.frequency_pct:.3f}%, {comp.classification}) across "
        f"{rarity.corpus_total} trading days. It first appeared on "
        f"{timeline.first_occurrence or 'n/a'}{absent_clause}. "
        f"{_decade_pattern_sentence(timeline)} {_rarity_drift_sentence(timeline.rarity_drift)}"
    )
    lines.extend(["", "C. Analog Context"])
    if bundle.analog_explanations:
        for idx, explanation in enumerate(bundle.analog_explanations, start=1):
            analog = explanation.analog
            lines.append(
                f"{idx}. {analog.snapshot_date} (similarity {explanation.breakdown.total:.2f}): "
                f"{_analog_one_liner(fp, explanation)}"
            )
        lines.append("")
        lines.append(_analog_characterization(fp, list(bundle.analog_explanations)))
    else:
        lines.append("No historical analogs available outside the query date.")
    lines.extend(["", "D. Episode Context"])
    strongest, assessment, episode_prose = _episode_context_lines(timeline)
    lines.append(f"Strongest overlap:      {strongest}")
    lines.append(f"Cluster/scatter:        {assessment}")
    lines.append("")
    lines.extend(episode_prose)
    lines.extend(["", FOOTER])
    return "\n".join(lines)


def run_atlas_narrative(snapshot_date: str | None = None) -> str:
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
        bundle = collect_narrative_bundle(query, index, corpus)
        return compose_narrative(bundle)
    finally:
        conn.close()
