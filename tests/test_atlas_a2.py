"""Atlas A2 — state frequency and rarity."""

import pytest

from umsm.atlas.rarity import (
    StateFrequencyIndex,
    classify_rarity,
    format_rarity_section,
    percentile_rank,
)
from tests.test_atlas_a0 import _fp


def _corpus() -> list:
    return [
        _fp("1986-01-02", l1="expansion", dissent=frozenset({"L3-L6"})),
        _fp("1990-06-01", l1="expansion", dissent=frozenset({"L3-L6"})),
        _fp("2000-01-01", l1="contraction", dissent=frozenset()),
        _fp("2010-01-01", l1="expansion", dissent=frozenset({"L1-L6"})),
        _fp("2020-01-01", l1="expansion", dissent=frozenset({"L3-L6"})),
    ]


def test_classify_rarity_buckets():
    assert classify_rarity(5.0) == "Very Common"
    assert classify_rarity(1.0) == "Common"
    assert classify_rarity(0.3) == "Uncommon"
    assert classify_rarity(0.08) == "Rare"
    assert classify_rarity(0.01) == "Very Rare"


def test_percentile_rank():
    assert percentile_rank(2.0) == pytest.approx(98.0)


def test_frequency_index_counts():
    corpus = _corpus()
    index = StateFrequencyIndex.build(corpus)
    assert index.corpus_total == 5
    assert index.regime_counts["growth_expansion"] == 5
    assert index.phase_tuple_counts[corpus[0].phases] == 4


def test_rarity_report_occurrences():
    corpus = _corpus()
    index = StateFrequencyIndex.build(corpus)
    report = index.report_for(corpus[0])
    assert report.composite.count == 3
    assert report.first_occurrence == "1986-01-02"
    assert report.most_recent_occurrence == "2020-01-01"
    assert ("1980s", 1) in report.decade_counts
    assert ("2020s", 1) in report.decade_counts


def test_dimension_breakdown():
    corpus = _corpus()
    index = StateFrequencyIndex.build(corpus)
    report = index.report_for(corpus[2])
    assert report.regime.count == 5
    assert report.phase_tuple.count == 1
    assert report.phase_tuple.frequency_pct == pytest.approx(20.0)
    assert report.phase_tuple.classification == "Very Common"


def test_format_rarity_section():
    corpus = _corpus()
    index = StateFrequencyIndex.build(corpus)
    lines = format_rarity_section(index.report_for(corpus[0]))
    text = "\n".join(lines)
    assert "Query state rarity" in text
    assert "by decade" in text
