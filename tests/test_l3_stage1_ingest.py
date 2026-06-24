"""L3 Stage 1 ingest map tests."""

from __future__ import annotations

from umsm.ingest.fred_csv import CSV_SERIES


def test_csv_map_includes_l3_series():
    assert "consumer_sentiment" in CSV_SERIES
    assert "vix_context" in CSV_SERIES
    assert CSV_SERIES["consumer_sentiment"][0] == "UMCSENT"
    assert CSV_SERIES["vix_context"][0] == "VIXCLS"
