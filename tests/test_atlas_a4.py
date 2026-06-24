"""Atlas A4 — rule-based narrative."""

import re

from umsm.atlas.narrative import (
    FOOTER,
    collect_narrative_bundle,
    compose_narrative,
    _analog_one_liner,
    _dissent_summary_sentence,
)
from umsm.atlas.rarity import StateFrequencyIndex
from umsm.atlas.explain import explain_analog
from tests.test_atlas_a0 import _fp

FORBIDDEN_PATTERNS = [
    re.compile(r"\bbuy\b", re.I),
    re.compile(r"\bsell\b", re.I),
    re.compile(r"\balpha\b", re.I),
    re.compile(r"rally after", re.I),
    re.compile(r"\bwill outperform\b", re.I),
]


def _corpus_e8() -> list:
    return [
        _fp("1986-01-02"),
        _fp("2025-03-04", l3="fear", l6="uptrend", dissent=frozenset({"L1-L3", "L3-L6"})),
        _fp("2025-08-01", l3="fear", l6="uptrend", dissent=frozenset({"L1-L3", "L3-L6"})),
        _fp("2026-06-24", l3="fear", l6="uptrend", dissent=frozenset({"L1-L3", "L3-L6"})),
    ]


def test_narrative_sections_present():
    corpus = _corpus_e8()
    query = corpus[-1]
    index = StateFrequencyIndex.build(corpus)
    text = compose_narrative(collect_narrative_bundle(query, index, corpus))
    assert "A. State Summary" in text
    assert "B. Historical Context" in text
    assert "C. Analog Context" in text
    assert "D. Episode Context" in text
    assert FOOTER in text


def test_e8_narrative_content():
    corpus = _corpus_e8()
    query = corpus[-1]
    index = StateFrequencyIndex.build(corpus)
    text = compose_narrative(collect_narrative_bundle(query, index, corpus))
    assert "elevated fear" in text
    assert "uptrending price" in text
    assert "Emerging" in text or "recent" in text


def test_dissent_summary_rules():
    empty = _fp("a", dissent=frozenset())
    l36 = _fp("b", dissent=frozenset({"L3-L6"}))
    multi = _fp("c", dissent=frozenset({"L1-L3", "L3-L6"}))
    assert "without registered" in _dissent_summary_sentence(empty)
    assert "L3-L6" in _dissent_summary_sentence(l36)
    assert "Multiple layer pairs" in _dissent_summary_sentence(multi)


def test_analog_one_liner_exact_match():
    query = _fp("q", l3="fear", l6="uptrend", dissent=frozenset({"L3-L6"}))
    analog = _fp("a", l3="fear", l6="uptrend", dissent=frozenset({"L3-L6"}))
    line = _analog_one_liner(query, explain_analog(query, analog))
    assert "Historical twin" in line


def test_no_forbidden_language():
    corpus = _corpus_e8()
    query = corpus[-1]
    index = StateFrequencyIndex.build(corpus)
    text = compose_narrative(collect_narrative_bundle(query, index, corpus))
    for pattern in FORBIDDEN_PATTERNS:
        assert not pattern.search(text)


def test_historical_context_fields():
    corpus = _corpus_e8()
    query = corpus[-1]
    index = StateFrequencyIndex.build(corpus)
    text = compose_narrative(collect_narrative_bundle(query, index, corpus))
    assert "Frequency:" in text
    assert "Rarity class:" in text
    assert "First occurrence:" in text
    assert "Peak period:" in text
    assert "Timeline classification:" in text
