"""Stabilization phase — episode registry and reporting."""

from umsm.snapshot.episodes import list_episodes, resolve_episode
from umsm.snapshot.staleness import staleness_band


def test_episode_registry_count():
    assert len(list_episodes()) == 8


def test_resolve_by_id_and_date():
    assert resolve_episode("E1").episode_id == "E1"
    assert resolve_episode("2008-09-15").episode_id == "E1"
    assert resolve_episode("unknown") is None


def test_staleness_bands():
    assert staleness_band(24) == "fresh"
    assert staleness_band(500) == "stale"
    assert staleness_band(2000) == "very_stale"
    assert staleness_band(None) == "missing"
