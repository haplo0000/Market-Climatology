"""Atlas A1 — analog match explanation."""

import pytest

from umsm.atlas.explain import (
    explain_analog,
    explain_nearest_matches,
    format_explain_results,
)
from tests.test_atlas_a0 import _fp


def test_contribution_breakdown_sums_to_total():
    query = _fp("2020-01-01")
    analog = _fp("2019-06-01", l3="fear")
    exp = explain_analog(query, analog)
    b = exp.breakdown
    expected = b.contribution_s2 + b.contribution_s3 + b.contribution_s4 + b.contribution_s5 + b.staleness_adj
    assert abs(expected - b.total) < 1e-9


def test_layer_match_mismatch_report():
    query = _fp("q", l3="fear")
    analog = _fp("a", l3="neutral")
    exp = explain_analog(query, analog)
    l3 = next(layer for layer in exp.layer_matches if layer.layer_code == "L3")
    assert l3.match is False
    assert exp.regime_match is True


def test_dissent_comparison_sets():
    query = _fp("q", dissent=frozenset({"L3-L6", "L1-L3"}))
    analog = _fp("a", dissent=frozenset({"L3-L6", "L2-L4"}))
    exp = explain_analog(query, analog)
    assert exp.dissent.shared == frozenset({"L3-L6"})
    assert exp.dissent.query_only == frozenset({"L1-L3"})
    assert exp.dissent.analog_only == frozenset({"L2-L4"})


def test_coherence_comparison():
    query = _fp("q", coherence=0.2)
    analog = _fp("a", coherence=0.8)
    exp = explain_analog(query, analog)
    assert exp.coherence.query_bucket == "low"
    assert exp.coherence.analog_bucket == "high"
    assert exp.coherence.bucket_match is False
    assert exp.coherence.delta == pytest.approx(0.6)


def test_staleness_comparison_penalty():
    query = _fp("q", macro="macro_fresh")
    analog = _fp("a", macro="macro_stale")
    exp = explain_analog(query, analog)
    assert exp.staleness.class_match is False
    assert exp.staleness.penalty == -0.1


def test_false_analog_warning():
    query = _fp("q", dissent=frozenset({"L1-L6"}))
    analog = _fp("a", dissent=frozenset())
    exp = explain_analog(query, analog)
    assert exp.false_analog_warning is not None


def test_format_explain_includes_sections():
    query = _fp("q")
    analog = _fp("a")
    text = format_explain_results(query, [explain_analog(query, analog)], rarity_section=["rarity block", ""])
    assert "Similarity contribution breakdown" in text
    assert "rarity block" in text
    assert "Match / mismatch" in text
    assert "Dissent comparison" in text
    assert "Coherence comparison" in text
    assert "Staleness comparison" in text
    assert "Not a forecast" in text


def test_explain_nearest_matches_count():
    query = _fp("q")
    corpus = [_fp("a"), _fp("b", l1="contraction")]
    from umsm.atlas.core import find_nearest

    matches = find_nearest(query, corpus, k=2)
    explanations = explain_nearest_matches(query, matches)
    assert len(explanations) == 2
