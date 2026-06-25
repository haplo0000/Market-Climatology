"""UI dashboard smoke tests — no live DB required for HTTP layer."""

from __future__ import annotations

from unittest.mock import patch

import pytest
from fastapi.testclient import TestClient

from ui.app import app
from ui.schemas.dashboard import (
    DashboardViewModel,
    L5View,
    LayerView,
    RarityView,
    TimelineView,
    TrustBannerView,
)
from ui.services.trust import evaluate_trust_banner


def _minimal_vm(**overrides) -> DashboardViewModel:
    base = DashboardViewModel(
        snapshot_date="2026-06-24",
        snapshot_id="abc12345-0000-0000-0000-000000000000",
        regime="growth_contraction",
        regime_confidence=0.72,
        latest_available_date="2026-06-24",
        min_date="1986-01-02",
        max_date="2026-06-24",
        layers=[
            LayerView(
                "L1",
                "L1 Credit",
                "expansion",
                0.8,
                "fresh",
                "fresh",
                True,
                "positive",
                "Credit expansion.",
            ),
        ],
        l5=L5View("fragmented", 0.45, "moderate", ["L3-L6"], 1),
        narrative_text="A. State Summary\nTest narrative.",
        story_heading="Today's Market Story",
        narrative_brief="A. State Summary\nTest narrative.",
        rarity=RarityView(12, 10000, 0.12, "Uncommon", 88.0),
        timeline=TimelineView("2008-09-15", "2026-06-24", "2008-2010", "clustered", "stable", 120),
        analogs=[],
        analog_summary="No strong analog cluster.",
        episodes=[],
        episode_verdict="no overlap",
        trust=TrustBannerView(level="ok", messages=[]),
        prompts=[],
    )
    for key, value in overrides.items():
        setattr(base, key, value)
    return base


@pytest.fixture
def client() -> TestClient:
    return TestClient(app)


@patch("ui.routes.dashboard.build_dashboard")
def test_dashboard_latest_html(mock_build, client: TestClient) -> None:
    mock_build.return_value = _minimal_vm()
    response = client.get("/")
    assert response.status_code == 200
    body = response.text
    assert "Daily Market Brief" in body
    assert "Generated from UMSM" in body
    assert "Market Story" in body
    assert "hero-title" in body
    assert "System Coherence" in body
    assert "Things worth investigating today" in body
    assert "No forecasts" in body
    assert "Historical context only. Not a forecast. Not trading advice." in body
    assert "no alpha claims" in body


@patch("ui.routes.dashboard.build_dashboard")
def test_dashboard_date_html(mock_build, client: TestClient) -> None:
    mock_build.return_value = _minimal_vm()
    response = client.get("/date/2026-06-24")
    assert response.status_code == 200
    assert "2026-06-24" in response.text


@patch("ui.routes.api.build_dashboard")
def test_api_dashboard_json(mock_build, client: TestClient) -> None:
    mock_build.return_value = _minimal_vm()
    response = client.get("/api/v1/dashboard/latest")
    assert response.status_code == 200
    data = response.json()
    assert data["snapshot_date"] == "2026-06-24"
    assert "footer_disclaimer" in data
    assert "Not a forecast" in data["footer_disclaimer"]


@patch("ui.routes.dashboard.build_dashboard")
def test_trust_banner_visible_when_caution(mock_build, client: TestClient) -> None:
    vm = _minimal_vm(
        trust=TrustBannerView(
            level="caution",
            messages=["Macro layers may reflect monthly releases forward-filled."],
        )
    )
    mock_build.return_value = vm
    response = client.get("/")
    assert response.status_code == 200
    assert "Trust notice" in response.text
    assert "caution" in response.text


def test_trust_banner_stale_macro() -> None:
    from types import SimpleNamespace

    timeline = SimpleNamespace(episode_overlaps=[])
    trust = evaluate_trust_banner(
        macro_staleness_class="macro_stale",
        l3_phase="fear",
        timeline=timeline,
        query_year=2026,
        top_analog_years=[2015],
    )
    assert trust.level == "caution"
    assert trust.messages
