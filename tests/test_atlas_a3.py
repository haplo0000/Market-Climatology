"""Atlas A3 — state timeline."""

import pytest

from umsm.atlas.rarity import StateFrequencyIndex
from umsm.atlas.timeline import build_timeline_report
from tests.test_atlas_a0 import _fp


def _corpus() -> list:
    return [
        _fp("1986-01-02"),
        _fp("1986-01-03"),
        _fp("2008-09-15", regime="liquidity_contraction", l1="late_cycle", l2="slowdown"),
        _fp("2008-09-16", regime="liquidity_contraction", l1="late_cycle", l2="slowdown"),
        _fp("2020-03-16", l3="fear", dissent=frozenset({"L3-L6"})),
    ]


def test_timeline_first_and_peak():
    corpus = _corpus()
    query = corpus[-1]
    index = StateFrequencyIndex.build(corpus)
    report = build_timeline_report(query, index, corpus)
    assert report.first_occurrence == "2020-03-16"
    assert report.peak.peak_year == "2020"
    assert report.cell_count == 1


def test_decade_counts_sum_to_cell():
    corpus = [
        _fp("2008-09-15", regime="liquidity_contraction"),
        _fp("2008-09-16", regime="liquidity_contraction"),
        _fp("2008-09-17", regime="liquidity_contraction"),
    ]
    query = corpus[0]
    index = StateFrequencyIndex.build(corpus)
    report = build_timeline_report(query, index, corpus)
    assert sum(row.count for row in report.decades) == report.cell_count


def test_streak_and_absence():
    corpus = [
        _fp("2000-01-03"),
        _fp("2000-01-04"),
        _fp("2000-01-05"),
        _fp("2000-01-06", l1="contraction"),
        _fp("2000-01-07", l1="contraction"),
        _fp("2000-01-08", l1="contraction"),
        _fp("2000-01-09", l1="contraction"),
        _fp("2000-01-10"),
    ]
    query = corpus[-1]
    index = StateFrequencyIndex.build(corpus)
    report = build_timeline_report(query, index, corpus)
    assert report.streaks.longest_streak == 3
    assert report.streaks.longest_absence == 4


def test_emerging_pattern():
    corpus = [
        _fp("1986-01-02"),
        _fp("2025-01-02", l3="fear", l6="uptrend", dissent=frozenset({"L3-L6"})),
        _fp("2025-01-03", l3="fear", l6="uptrend", dissent=frozenset({"L3-L6"})),
        _fp("2026-06-24", l3="fear", l6="uptrend", dissent=frozenset({"L3-L6"})),
    ]
    query = corpus[-1]
    index = StateFrequencyIndex.build(corpus)
    report = build_timeline_report(query, index, corpus)
    assert report.decade_pattern == "Emerging"
    assert report.rarity_drift == "Emerging"


def test_episode_overlap_lehman():
    corpus = [
        _fp("2008-09-15", regime="liquidity_contraction", l1="late_cycle"),
        _fp("2008-09-16", regime="liquidity_contraction", l1="late_cycle"),
    ]
    query = corpus[0]
    index = StateFrequencyIndex.build(corpus)
    report = build_timeline_report(query, index, corpus)
    e1 = next(row for row in report.episode_overlaps if row.episode_id == "E1")
    assert e1.days_in_window == 2
