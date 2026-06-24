"""L3 Stage 1 catalog isolation tests."""

from __future__ import annotations

import yaml

from umsm.paths import PROJECT_ROOT


def test_catalog_no_price_on_l3():
    with open(PROJECT_ROOT / "config" / "series_catalog.yaml", encoding="utf-8") as f:
        catalog = yaml.safe_load(f)
    l3_series = {
        k: v for k, v in catalog["series"].items() if v.get("primary_layer") == "L3"
    }
    assert l3_series
    for sid, spec in l3_series.items():
        assert spec.get("is_price_series") is not True, sid


def test_vix_is_context_role():
    with open(PROJECT_ROOT / "config" / "series_catalog.yaml", encoding="utf-8") as f:
        catalog = yaml.safe_load(f)
    assert catalog["series"]["vix_context"]["layer_role"] == "context"


def test_umcsent_is_primary_role():
    with open(PROJECT_ROOT / "config" / "series_catalog.yaml", encoding="utf-8") as f:
        catalog = yaml.safe_load(f)
    assert catalog["series"]["consumer_sentiment"]["layer_role"] == "primary"


def test_l3_context_not_phase_driving_in_config():
    with open(PROJECT_ROOT / "config" / "layers.yaml", encoding="utf-8") as f:
        layers = yaml.safe_load(f)
    assert layers["l3"]["status"] == "active"
    assert layers["l3"]["context"]["vix_phase_driving"] is False
