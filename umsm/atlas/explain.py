"""Atlas A1 — explain why analogs match (retrospective only)."""

from __future__ import annotations

from dataclasses import dataclass

from umsm.atlas.core import (
    MACRO_LAYERS,
    PHASE_LAYERS,
    AtlasFingerprint,
    NearestMatch,
    SimilarityBreakdown,
    TOP_K,
    W_S2,
    W_S3,
    W_S4,
    W_S5,
    find_nearest,
    fingerprint_from_snapshot,
    load_all_fingerprints,
    similarity_score,
)
from umsm.atlas.rarity import StateFrequencyIndex, format_rarity_section
from umsm.atlas.timeline import build_timeline_report, format_timeline_section
from umsm.config import db_path
from umsm.db.connection import connect
from umsm.snapshot.composer import fetch_snapshot


@dataclass(frozen=True)
class LayerMatch:
    layer_code: str
    query_phase: str | None
    analog_phase: str | None
    match: bool


@dataclass(frozen=True)
class DissentComparison:
    shared: frozenset[str]
    query_only: frozenset[str]
    analog_only: frozenset[str]
    jaccard_weighted: float


@dataclass(frozen=True)
class CoherenceComparison:
    query_value: float
    analog_value: float
    delta: float
    query_bucket: str
    analog_bucket: str
    bucket_match: bool
    proximity_score: float


@dataclass(frozen=True)
class StalenessComparison:
    query_class: str
    analog_class: str
    class_match: bool
    penalty: float
    layer_hours: tuple[tuple[str, str, str], ...]


@dataclass(frozen=True)
class AnalogExplanation:
    analog: AtlasFingerprint
    breakdown: SimilarityBreakdown
    layer_matches: tuple[LayerMatch, ...]
    regime_match: bool
    l5_match: bool
    dissent: DissentComparison
    coherence: CoherenceComparison
    staleness: StalenessComparison
    false_analog_warning: str | None


def _format_hours(hours: float | None) -> str:
    if hours is None:
        return "n/a"
    return f"{hours:.0f}h ({hours / 24:.1f}d)"


def _dissent_comparison(query: AtlasFingerprint, analog: AtlasFingerprint) -> DissentComparison:
    shared = query.dissent_signature & analog.dissent_signature
    query_only = query.dissent_signature - analog.dissent_signature
    analog_only = analog.dissent_signature - query.dissent_signature
    breakdown = similarity_score(query, analog)
    return DissentComparison(
        shared=shared,
        query_only=query_only,
        analog_only=analog_only,
        jaccard_weighted=breakdown.s3_dissent,
    )


def _coherence_comparison(query: AtlasFingerprint, analog: AtlasFingerprint) -> CoherenceComparison:
    delta = abs(query.coherence - analog.coherence)
    breakdown = similarity_score(query, analog)
    return CoherenceComparison(
        query_value=query.coherence,
        analog_value=analog.coherence,
        delta=delta,
        query_bucket=query.coherence_bucket,
        analog_bucket=analog.coherence_bucket,
        bucket_match=query.coherence_bucket == analog.coherence_bucket,
        proximity_score=breakdown.s5_coherence,
    )


def _staleness_comparison(query: AtlasFingerprint, analog: AtlasFingerprint) -> StalenessComparison:
    q_hours = query.macro_hours_dict()
    a_hours = analog.macro_hours_dict()
    layer_rows: list[tuple[str, str, str]] = []
    for code in MACRO_LAYERS:
        layer_rows.append(
            (code, _format_hours(q_hours.get(code)), _format_hours(a_hours.get(code)))
        )
    breakdown = similarity_score(query, analog)
    return StalenessComparison(
        query_class=query.macro_staleness_class,
        analog_class=analog.macro_staleness_class,
        class_match=query.macro_staleness_class == analog.macro_staleness_class,
        penalty=breakdown.staleness_adj,
        layer_hours=tuple(layer_rows),
    )


def _false_analog_warning(query: AtlasFingerprint, analog: AtlasFingerprint) -> str | None:
    phase_a = query.phase_dict()
    phase_b = analog.phase_dict()
    phases_match = all(phase_a.get(c) == phase_b.get(c) for c in PHASE_LAYERS)
    if not phases_match:
        return None
    if query.dissent_signature == analog.dissent_signature:
        return None
    return (
        "Phases match but dissent signatures differ — weaker structural match "
        "(see dissent comparison)."
    )


def explain_analog(query: AtlasFingerprint, analog: AtlasFingerprint) -> AnalogExplanation:
    breakdown = similarity_score(query, analog)
    phase_a = query.phase_dict()
    phase_b = analog.phase_dict()
    layer_matches = tuple(
        LayerMatch(
            layer_code=code,
            query_phase=phase_a.get(code),
            analog_phase=phase_b.get(code),
            match=phase_a.get(code) == phase_b.get(code),
        )
        for code in PHASE_LAYERS
    )
    return AnalogExplanation(
        analog=analog,
        breakdown=breakdown,
        layer_matches=layer_matches,
        regime_match=query.regime == analog.regime,
        l5_match=query.l5_phase == analog.l5_phase,
        dissent=_dissent_comparison(query, analog),
        coherence=_coherence_comparison(query, analog),
        staleness=_staleness_comparison(query, analog),
        false_analog_warning=_false_analog_warning(query, analog),
    )


def explain_nearest_matches(
    query: AtlasFingerprint,
    matches: list[NearestMatch],
) -> list[AnalogExplanation]:
    return [explain_analog(query, match.fingerprint) for match in matches]


def _format_set_label(pairs: frozenset[str]) -> str:
    if not pairs:
        return "(none)"
    return ", ".join(sorted(pairs))


def _format_contribution_lines(breakdown: SimilarityBreakdown) -> list[str]:
    rows = [
        ("phase match (S2)", breakdown.s2_norm, breakdown.contribution_s2, W_S2),
        ("dissent Jaccard (S3)", breakdown.s3_dissent, breakdown.contribution_s3, W_S3),
        ("polarity cosine (S4)", breakdown.s4_polarity, breakdown.contribution_s4, W_S4),
        ("coherence proximity (S5)", breakdown.s5_coherence, breakdown.contribution_s5, W_S5),
    ]
    lines = ["    Component              raw      weight   contribution"]
    for label, raw, contrib, weight in rows:
        lines.append(f"    {label:22} {raw:6.3f}   x{weight:.2f}   {contrib:+.4f}")
    if breakdown.staleness_adj != 0.0:
        lines.append(f"    staleness penalty      {'n/a':>6}   fixed    {breakdown.staleness_adj:+.4f}")
    lines.append(f"    {'TOTAL':22} {'':>6}          {breakdown.total:+.4f}")
    return lines


def _format_single_explanation(rank: int, query: AtlasFingerprint, exp: AnalogExplanation) -> list[str]:
    analog = exp.analog
    lines = [
        f"--- Analog #{rank}: {analog.snapshot_date}  similarity={exp.breakdown.total:.4f} ---",
        "",
        "  Similarity contribution breakdown:",
        *_format_contribution_lines(exp.breakdown),
        "",
        "  Match / mismatch:",
        f"    regime:  {query.regime} vs {analog.regime}  "
        f"[{'MATCH' if exp.regime_match else 'MISMATCH'}]",
        f"    L5:      {query.l5_phase or 'n/a'} vs {analog.l5_phase or 'n/a'}  "
        f"[{'MATCH' if exp.l5_match else 'MISMATCH'}]",
    ]
    for layer in exp.layer_matches:
        status = "MATCH" if layer.match else "MISMATCH"
        lines.append(
            f"    {layer.layer_code}:  {layer.query_phase or '?'} vs {layer.analog_phase or '?'}  "
            f"[{status}]"
        )
    lines.append("")
    lines.append("  Dissent comparison:")
    lines.append(f"    shared:       {_format_set_label(exp.dissent.shared)}")
    lines.append(f"    query only:   {_format_set_label(exp.dissent.query_only)}")
    lines.append(f"    analog only:  {_format_set_label(exp.dissent.analog_only)}")
    lines.append(f"    weighted Jaccard (S3): {exp.dissent.jaccard_weighted:.3f}")
    lines.append("")
    lines.append("  Coherence comparison:")
    lines.append(
        f"    query:  {exp.coherence.query_value:.3f} ({exp.coherence.query_bucket})"
    )
    lines.append(
        f"    analog: {exp.coherence.analog_value:.3f} ({exp.coherence.analog_bucket})"
    )
    lines.append(
        f"    delta:  {exp.coherence.delta:.3f}  "
        f"bucket [{'MATCH' if exp.coherence.bucket_match else 'MISMATCH'}]  "
        f"proximity (S5): {exp.coherence.proximity_score:.3f}"
    )
    lines.append("")
    lines.append("  Staleness comparison:")
    lines.append(
        f"    macro class: {exp.staleness.query_class} vs {exp.staleness.analog_class}  "
        f"[{'MATCH' if exp.staleness.class_match else 'MISMATCH'}]"
    )
    if exp.staleness.penalty != 0.0:
        lines.append(f"    penalty applied: {exp.staleness.penalty:+.2f}")
    lines.append("    L2/L3/L4 hours (query vs analog):")
    for code, q_h, a_h in exp.staleness.layer_hours:
        lines.append(f"      {code}:  {q_h}  vs  {a_h}")
    if exp.false_analog_warning:
        lines.append("")
        lines.append(f"  Warning: {exp.false_analog_warning}")
    lines.append("")
    return lines


def format_explain_results(
    query: AtlasFingerprint,
    explanations: list[AnalogExplanation],
    *,
    rarity_section: list[str] | None = None,
) -> str:
    lines = [
        "UMSM Market State Atlas (A1/A2/A3) - analog match explanation",
        "Retrospective state comparison only. Not a forecast. Not trading advice.",
        "",
        f"Query date:  {query.snapshot_date}",
        f"Query state: {query.regime} | {query.phase_tuple_label()}",
        f"             L5={query.l5_phase or 'n/a'} | dissent={query.dissent_summary()}",
        "",
    ]
    if rarity_section:
        lines.extend(rarity_section)
    lines.extend([
        f"Explaining top {len(explanations)} analog(s):",
        "",
    ])
    for rank, exp in enumerate(explanations, start=1):
        lines.extend(_format_single_explanation(rank, query, exp))
    return "\n".join(lines).rstrip()


def run_atlas_explain(snapshot_date: str | None = None) -> str:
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
        rarity = format_rarity_section(index.report_for(query))
        timeline = format_timeline_section(build_timeline_report(query, index, corpus))
        matches = find_nearest(query, corpus, k=TOP_K, exclude_date=query.snapshot_date)
        explanations = explain_nearest_matches(query, matches)
        return format_explain_results(
            query,
            explanations,
            rarity_section=rarity + timeline,
        )
    finally:
        conn.close()
