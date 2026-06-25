"""Aggregated dashboard view model — imports umsm/atlas only."""

from __future__ import annotations

import sqlite3
from typing import Any

from umsm.atlas.core import fingerprint_from_snapshot, load_all_fingerprints
from umsm.atlas.narrative import (
    _analog_characterization,
    _analog_one_liner,
    _peak_period_label,
    collect_narrative_bundle,
    compose_narrative,
)
from umsm.atlas.rarity import StateFrequencyIndex
from umsm.db.connection import connect

from ui.config import sqlite_path
from ui.schemas.dashboard import (
    AnalogView,
    DashboardViewModel,
    EpisodeView,
    L5View,
    LayerView,
    RarityView,
    TimelineView,
)
from ui.services.presentation import (
    LAYER_DISPLAY_NAMES,
    format_narrative_brief,
    layer_summary,
    phase_tone,
    story_heading,
)
from ui.services.prompts import build_prompts
from ui.services.snapshot import (
    LAYER_ORDER,
    corpus_bounds,
    layer_staleness_band,
    load_snapshot,
    suggest_nearest_date,
)
from ui.services.trust import evaluate_trust_banner


class DashboardNotFoundError(Exception):
    def __init__(self, requested: str, suggestion: str | None) -> None:
        self.requested = requested
        self.suggestion = suggestion
        super().__init__(f"No snapshot for date: {requested}")


class DashboardEmptyError(Exception):
    pass


def _prev_trading_date(conn: sqlite3.Connection, snapshot_date: str) -> str:
    row = conn.execute(
        """
        SELECT snapshot_date FROM system_snapshots
        WHERE snapshot_date < ?
        ORDER BY snapshot_date DESC LIMIT 1
        """,
        (snapshot_date,),
    ).fetchone()
    return row[0] if row else snapshot_date


def _l5_from_snapshot(snapshot: dict[str, Any]) -> L5View:
    l5_layer = next(
        (layer for layer in snapshot["layer_states"] if layer["layer_code"] == "L5"),
        None,
    )
    state = (l5_layer or {}).get("state_data") or {}
    dissent_map = snapshot.get("dissent_map") or []
    pairs = [str(entry.get("pair", "?")) for entry in dissent_map if entry.get("pair")]
    coherence = state.get("cross_layer_coherence")
    from umsm.atlas.core import coherence_bucket

    return L5View(
        phase=(l5_layer or {}).get("phase"),
        coherence=float(coherence) if coherence is not None else None,
        coherence_bucket=coherence_bucket(float(coherence) if coherence is not None else None),
        dissent_pairs=pairs,
        dissent_count=len(pairs),
    )


def _layers_from_snapshot(snapshot: dict[str, Any]) -> list[LayerView]:
    by_code = {layer["layer_code"]: layer for layer in snapshot["layer_states"]}
    layers: list[LayerView] = []
    for code in LAYER_ORDER:
        layer = by_code.get(code)
        if not layer:
            continue
        band, label = layer_staleness_band(snapshot, code)
        layers.append(
            LayerView(
                code=code,
                display_name=LAYER_DISPLAY_NAMES.get(code, code),
                phase=layer.get("phase"),
                confidence=layer.get("confidence"),
                staleness_band=band,
                staleness_label=label,
                active=bool(layer.get("active", True)),
                tone=phase_tone(layer.get("phase")),
                summary=layer_summary(code, layer.get("phase")),
            )
        )
    return layers


def build_dashboard(snapshot_date: str | None = None) -> DashboardViewModel:
    conn = connect(sqlite_path())
    try:
        count = conn.execute("SELECT COUNT(*) FROM system_snapshots").fetchone()[0]
        if count == 0:
            raise DashboardEmptyError("No snapshots found. Run: python -m umsm snapshot build")

        min_date, max_date, latest_date = corpus_bounds(conn)
        if latest_date is None:
            raise DashboardEmptyError("No snapshots found. Run: python -m umsm snapshot build")

        resolved_date = snapshot_date
        if snapshot_date and snapshot_date != "latest":
            snapshot = load_snapshot(conn, snapshot_date)
            if snapshot is None:
                suggestion = suggest_nearest_date(conn, snapshot_date)
                raise DashboardNotFoundError(snapshot_date, suggestion)
        else:
            resolved_date = latest_date
            snapshot = load_snapshot(conn, None)
            if snapshot is None:
                raise DashboardEmptyError("No snapshots found. Run: python -m umsm snapshot build")

        assert snapshot is not None
        query = fingerprint_from_snapshot(snapshot)
        corpus = load_all_fingerprints(conn)
        index = StateFrequencyIndex.build(corpus)
        bundle = collect_narrative_bundle(query, index, corpus)
        rarity_report = bundle.rarity
        timeline = bundle.timeline
        comp = rarity_report.composite

        ig = snapshot.get("interaction_graph") or {}
        regime = ig.get("regime_code") or query.regime
        regime_conf = ig.get("regime_confidence")

        analogs = [
            AnalogView(
                date=exp.analog.snapshot_date,
                similarity=exp.breakdown.total,
                one_liner=_analog_one_liner(query, exp),
            )
            for exp in bundle.analog_explanations
        ]
        analog_years = [int(a.date[:4]) for a in analogs]

        episodes = [
            EpisodeView(
                episode_id=row.episode_id,
                name=row.name,
                days_in_window=row.days_in_window,
                overlap_pct=row.overlap_pct,
            )
            for row in timeline.episode_overlaps
            if row.days_in_window > 0
        ][:3]

        l3_phase = query.phase_dict().get("L3")
        trust = evaluate_trust_banner(
            macro_staleness_class=query.macro_staleness_class,
            l3_phase=l3_phase,
            timeline=timeline,
            query_year=int(query.snapshot_date[:4]),
            top_analog_years=analog_years,
        )

        prompts = build_prompts(
            bundle,
            query.snapshot_date,
            prev_trading_date=_prev_trading_date(conn, query.snapshot_date),
        )

        narrative_raw = compose_narrative(bundle)

        return DashboardViewModel(
            snapshot_date=query.snapshot_date,
            snapshot_id=str(snapshot.get("snapshot_id", "")),
            regime=str(regime),
            regime_confidence=float(regime_conf) if regime_conf is not None else None,
            latest_available_date=latest_date,
            min_date=min_date or latest_date,
            max_date=max_date or latest_date,
            layers=_layers_from_snapshot(snapshot),
            l5=_l5_from_snapshot(snapshot),
            narrative_text=narrative_raw,
            story_heading=story_heading(query.snapshot_date, latest_date),
            narrative_brief=format_narrative_brief(narrative_raw),
            rarity=RarityView(
                count=comp.count,
                corpus_total=rarity_report.corpus_total,
                frequency_pct=comp.frequency_pct,
                classification=comp.classification,
                percentile=comp.percentile_rank,
            ),
            timeline=TimelineView(
                first_occurrence=timeline.first_occurrence,
                last_occurrence=timeline.last_occurrence,
                peak_period=_peak_period_label(timeline),
                decade_pattern=timeline.decade_pattern,
                rarity_drift=timeline.rarity_drift,
                longest_absence=timeline.streaks.longest_absence,
            ),
            analogs=analogs,
            analog_summary=_analog_characterization(query, list(bundle.analog_explanations)),
            episodes=episodes,
            episode_verdict=timeline.episode_verdict,
            trust=trust,
            prompts=prompts,
        )
    finally:
        conn.close()
