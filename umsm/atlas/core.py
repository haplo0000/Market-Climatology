"""Atlas A0 — fingerprint generation and fixed-weight similarity."""

from __future__ import annotations

import json
import sqlite3
from dataclasses import dataclass
from math import isfinite
from typing import Any

from umsm.config import db_path, load_layers_config
from umsm.db.connection import connect
from umsm.snapshot.composer import fetch_snapshot

PHASE_LAYERS = ("L1", "L2", "L3", "L4", "L6")
LAYER_WEIGHT = 0.12
MAX_S2 = LAYER_WEIGHT * len(PHASE_LAYERS)
DISSENT_L36_WEIGHT = 0.3
MACRO_STALE_HOURS = 720.0  # 30 days — docs/STALENESS_POLICY.md
MACRO_LAYERS = ("L2", "L3", "L4")
TOP_K = 10

# Pre-registered combined weights — docs/PHASE_4_MARKET_STATE_ATLAS_PLAN.md
W_S2 = 0.55
W_S3 = 0.20
W_S4 = 0.15
W_S5 = 0.05
STALENESS_PENALTY = -0.1


def coherence_bucket(value: float | None) -> str:
    if value is None or not isfinite(value):
        return "unknown"
    if value < 0.35:
        return "low"
    if value <= 0.70:
        return "mid"
    return "high"


def _phase_to_polarity(layer: str, phase: str | None, maps: dict[str, Any]) -> float:
    if phase is None:
        return 0.0
    layer_map = maps.get(layer, {})
    if phase not in layer_map:
        return 0.0
    return float(layer_map[phase])


def _layer_staleness_hours(staleness_map: dict[str, Any], layer_code: str) -> float | None:
    info = staleness_map.get(layer_code) or {}
    hours = info.get("hours")
    if hours is None or (isinstance(hours, (int, float)) and hours >= 9999):
        return None
    return float(hours)


def _macro_staleness_class(staleness_map: dict[str, Any]) -> str:
    hours_list: list[float | None] = []
    for code in MACRO_LAYERS:
        info = staleness_map.get(code) or {}
        hours = info.get("hours")
        if hours is None or (isinstance(hours, (int, float)) and hours >= 9999):
            hours_list.append(None)
        else:
            hours_list.append(float(hours))

    if any(h is None for h in hours_list):
        return "mixed"
    if all(h <= MACRO_STALE_HOURS for h in hours_list):
        return "macro_fresh"
    if any(h > MACRO_STALE_HOURS for h in hours_list):
        return "macro_stale"
    return "mixed"


def _dissent_pair_weight(pair: str) -> float:
    return DISSENT_L36_WEIGHT if pair == "L3-L6" else 1.0


@dataclass(frozen=True)
class AtlasFingerprint:
    snapshot_date: str
    regime: str
    phases: tuple[tuple[str, str | None], ...]
    l5_phase: str | None
    dissent_signature: frozenset[str]
    coherence: float
    coherence_bucket: str
    polarity: tuple[float, ...]
    macro_staleness_class: str
    macro_layer_hours: tuple[tuple[str, float | None], ...]

    def phase_dict(self) -> dict[str, str | None]:
        return dict(self.phases)

    def phase_tuple_label(self) -> str:
        parts = [f"{code}={self.phase_dict().get(code, '?')}" for code in PHASE_LAYERS]
        return ", ".join(parts)

    def dissent_summary(self) -> str:
        if not self.dissent_signature:
            return "none"
        return ", ".join(sorted(self.dissent_signature))

    def macro_hours_dict(self) -> dict[str, float | None]:
        return dict(self.macro_layer_hours)


@dataclass(frozen=True)
class SimilarityBreakdown:
    s2_norm: float
    s3_dissent: float
    s4_polarity: float
    s5_coherence: float
    staleness_adj: float
    total: float

    @property
    def contribution_s2(self) -> float:
        return W_S2 * self.s2_norm

    @property
    def contribution_s3(self) -> float:
        return W_S3 * self.s3_dissent

    @property
    def contribution_s4(self) -> float:
        return W_S4 * self.s4_polarity

    @property
    def contribution_s5(self) -> float:
        return W_S5 * self.s5_coherence


def fingerprint_from_snapshot(snapshot: dict[str, Any]) -> AtlasFingerprint:
    layers = {entry["layer_code"]: entry for entry in snapshot["layer_states"]}
    phases = tuple((code, layers[code].get("phase") if code in layers else None) for code in PHASE_LAYERS)

    l5_entry = layers.get("L5") or {}
    l5_state = l5_entry.get("state_data") or {}
    l5_phase = l5_entry.get("phase")
    raw_coherence = l5_state.get("cross_layer_coherence")
    coherence = float(raw_coherence) if raw_coherence is not None else 0.0

    dissent_map = snapshot.get("dissent_map") or []
    dissent_sig = frozenset(
        str(entry["pair"]) for entry in dissent_map if entry.get("pair") is not None
    )

    interaction_graph = snapshot.get("interaction_graph") or {}
    metadata = snapshot.get("metadata") or {}
    regime = interaction_graph.get("regime_code") or metadata.get("regime_code") or "unknown"

    polarity_maps = load_layers_config()["l5"]["polarity_maps"]
    phase_lookup = dict(phases)
    polarity = tuple(
        _phase_to_polarity(code, phase_lookup.get(code), polarity_maps) for code in PHASE_LAYERS
    )

    staleness_map = snapshot.get("staleness_map") or {}
    macro_class = _macro_staleness_class(staleness_map)
    macro_hours = tuple(
        (code, _layer_staleness_hours(staleness_map, code)) for code in MACRO_LAYERS
    )

    return AtlasFingerprint(
        snapshot_date=snapshot["snapshot_date"],
        regime=str(regime),
        phases=phases,
        l5_phase=l5_phase,
        dissent_signature=dissent_sig,
        coherence=coherence,
        coherence_bucket=coherence_bucket(coherence),
        polarity=polarity,
        macro_staleness_class=macro_class,
        macro_layer_hours=macro_hours,
    )


def _s2_norm(a: AtlasFingerprint, b: AtlasFingerprint) -> float:
    phase_a = a.phase_dict()
    phase_b = b.phase_dict()
    score = sum(
        LAYER_WEIGHT for code in PHASE_LAYERS if phase_a.get(code) == phase_b.get(code)
    )
    return score / MAX_S2 if MAX_S2 > 0 else 0.0


def _s3_dissent_jaccard(a: AtlasFingerprint, b: AtlasFingerprint) -> float:
    union = a.dissent_signature | b.dissent_signature
    if not union:
        return 1.0
    intersection = a.dissent_signature & b.dissent_signature
    w_inter = sum(_dissent_pair_weight(pair) for pair in intersection)
    w_union = sum(_dissent_pair_weight(pair) for pair in union)
    return w_inter / w_union if w_union > 0 else 0.0


def _s4_polarity_cosine(a: AtlasFingerprint, b: AtlasFingerprint) -> float:
    dot = sum(x * y for x, y in zip(a.polarity, b.polarity))
    norm_a = sum(x * x for x in a.polarity) ** 0.5
    norm_b = sum(x * x for x in b.polarity) ** 0.5
    if norm_a == 0.0 and norm_b == 0.0:
        return 1.0
    if norm_a == 0.0 or norm_b == 0.0:
        return 0.0
    return dot / (norm_a * norm_b)


def _s5_coherence_proximity(a: AtlasFingerprint, b: AtlasFingerprint) -> float:
    return 1.0 - abs(a.coherence - b.coherence)


def similarity_score(a: AtlasFingerprint, b: AtlasFingerprint) -> SimilarityBreakdown:
    s2 = _s2_norm(a, b)
    s3 = _s3_dissent_jaccard(a, b)
    s4 = _s4_polarity_cosine(a, b)
    s5 = _s5_coherence_proximity(a, b)
    staleness_adj = STALENESS_PENALTY if a.macro_staleness_class != b.macro_staleness_class else 0.0
    total = W_S2 * s2 + W_S3 * s3 + W_S4 * s4 + W_S5 * s5 + staleness_adj
    return SimilarityBreakdown(
        s2_norm=s2,
        s3_dissent=s3,
        s4_polarity=s4,
        s5_coherence=s5,
        staleness_adj=staleness_adj,
        total=total,
    )


def _parse_row_to_snapshot(row: sqlite3.Row) -> dict[str, Any]:
    interaction_graph = json.loads(row["interaction_graph"])
    return {
        "snapshot_date": row["snapshot_date"],
        "layer_states": json.loads(row["layer_states"]),
        "interaction_graph": interaction_graph,
        "staleness_map": json.loads(row["staleness_map"]),
        "dissent_map": json.loads(row["dissent_map"]),
        "metadata": {"regime_code": interaction_graph.get("regime_code")},
    }


def load_all_fingerprints(conn: sqlite3.Connection) -> list[AtlasFingerprint]:
    rows = conn.execute(
        """
        SELECT snapshot_date, layer_states, interaction_graph, staleness_map, dissent_map
        FROM system_snapshots
        ORDER BY snapshot_date
        """
    ).fetchall()
    return [fingerprint_from_snapshot(_parse_row_to_snapshot(row)) for row in rows]


@dataclass(frozen=True)
class NearestMatch:
    fingerprint: AtlasFingerprint
    breakdown: SimilarityBreakdown


def find_nearest(
    query: AtlasFingerprint,
    corpus: list[AtlasFingerprint],
    *,
    k: int = TOP_K,
    exclude_date: str | None = None,
) -> list[NearestMatch]:
    scored: list[NearestMatch] = []
    for candidate in corpus:
        if exclude_date and candidate.snapshot_date == exclude_date:
            continue
        if candidate.snapshot_date == query.snapshot_date:
            continue
        breakdown = similarity_score(query, candidate)
        scored.append(NearestMatch(fingerprint=candidate, breakdown=breakdown))
    scored.sort(key=lambda match: match.breakdown.total, reverse=True)
    return scored[:k]


def format_nearest_results(
    query: AtlasFingerprint,
    matches: list[NearestMatch],
) -> str:
    lines = [
        "UMSM Market State Atlas (A0) - retrospective analog search",
        "Not a forecast. Not trading advice. Historical state similarity only.",
        "",
        f"Query date:     {query.snapshot_date}",
        f"Query regime:   {query.regime}",
        f"Query phases:   {query.phase_tuple_label()}",
        f"Query L5:       {query.l5_phase or 'n/a'} ({query.coherence_bucket} coherence)",
        f"Query dissent:  {query.dissent_summary()}",
        "",
        f"Top {len(matches)} historical analogs:",
        "",
    ]
    for rank, match in enumerate(matches, start=1):
        fp = match.fingerprint
        score = match.breakdown.total
        lines.append(f"  {rank}. {fp.snapshot_date}  similarity={score:.4f}")
        lines.append(f"     regime:   {fp.regime}")
        lines.append(f"     phases:   {fp.phase_tuple_label()}")
        lines.append(f"     L5:       {fp.l5_phase or 'n/a'} ({fp.coherence_bucket})")
        lines.append(f"     dissent:  {fp.dissent_summary()}")
        lines.append("")
    return "\n".join(lines).rstrip()


def run_atlas_nearest(snapshot_date: str | None = None) -> str:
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
        matches = find_nearest(query, corpus, k=TOP_K, exclude_date=query.snapshot_date)
        return format_nearest_results(query, matches)
    finally:
        conn.close()
