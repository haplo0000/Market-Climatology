"""Atlas A0 — fingerprint and similarity (no DB required)."""

from umsm.atlas.core import (
    AtlasFingerprint,
    coherence_bucket,
    fingerprint_from_snapshot,
    find_nearest,
    similarity_score,
)


def _fp(
    date: str,
    *,
    l1="expansion",
    l2="expansion",
    l3="neutral",
    l4="stable",
    l6="uptrend",
    l5="mixed",
    coherence=0.5,
    dissent: frozenset[str] | None = None,
    regime="growth_expansion",
    macro="macro_fresh",
) -> AtlasFingerprint:
    phases = (("L1", l1), ("L2", l2), ("L3", l3), ("L4", l4), ("L6", l6))
    return AtlasFingerprint(
        snapshot_date=date,
        regime=regime,
        phases=phases,
        l5_phase=l5,
        dissent_signature=dissent or frozenset(),
        coherence=coherence,
        coherence_bucket=coherence_bucket(coherence),
        polarity=(1.0, 1.0, 0.0, 0.0, 1.0),
        macro_staleness_class=macro,
        macro_layer_hours=(("L2", 100.0), ("L3", 100.0), ("L4", 100.0)),
    )


def test_coherence_buckets():
    assert coherence_bucket(0.2) == "low"
    assert coherence_bucket(0.5) == "mid"
    assert coherence_bucket(0.8) == "high"


def test_identical_fingerprints_score_highest():
    a = _fp("2020-01-01")
    b = _fp("2019-01-01")
    c = _fp("2018-01-01", l1="contraction", l2="contraction", l6="downtrend", regime="liquidity_contraction")
    same = similarity_score(a, b).total
    diff = similarity_score(a, c).total
    assert same > diff


def test_dissent_jaccard_downweights_l36():
    a = _fp("a", dissent=frozenset({"L3-L6"}))
    b = _fp("b", dissent=frozenset({"L3-L6"}))
    c = _fp("c", dissent=frozenset({"L1-L6"}))
    assert similarity_score(a, b).s3_dissent == 1.0
    assert similarity_score(a, c).s3_dissent < 1.0


def test_staleness_penalty():
    fresh = _fp("a", macro="macro_fresh")
    stale = _fp("b", macro="macro_stale")
    assert similarity_score(fresh, stale).staleness_adj == -0.1


def test_fingerprint_from_snapshot():
    snapshot = {
        "snapshot_date": "2020-03-16",
        "layer_states": [
            {"layer_code": "L1", "phase": "expansion", "state_data": {}},
            {"layer_code": "L2", "phase": "contraction", "state_data": {}},
            {"layer_code": "L3", "phase": "fear", "state_data": {}},
            {"layer_code": "L4", "phase": "deteriorating", "state_data": {}},
            {
                "layer_code": "L5",
                "phase": "fragmented",
                "state_data": {"cross_layer_coherence": 0.25, "dissent_pairs": [{"pair": "L3-L6"}]},
            },
            {"layer_code": "L6", "phase": "downtrend", "state_data": {}},
        ],
        "interaction_graph": {"regime_code": "growth_contraction"},
        "staleness_map": {
            "L2": {"hours": 100},
            "L3": {"hours": 100},
            "L4": {"hours": 100},
        },
        "dissent_map": [{"pair": "L3-L6"}],
        "metadata": {},
    }
    fp = fingerprint_from_snapshot(snapshot)
    assert fp.regime == "growth_contraction"
    assert fp.l5_phase == "fragmented"
    assert fp.coherence_bucket == "low"
    assert "L3-L6" in fp.dissent_signature


def test_find_nearest_excludes_query_date():
    query = _fp("2020-06-01")
    corpus = [_fp("2020-06-01"), _fp("2019-06-01"), _fp("2018-06-01")]
    matches = find_nearest(query, corpus, k=2)
    dates = [m.fingerprint.snapshot_date for m in matches]
    assert "2020-06-01" not in dates
    assert len(matches) == 2
