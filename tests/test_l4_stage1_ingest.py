"""L4 Stage 1 ingest map tests."""

from __future__ import annotations

from umsm.ingest.fred_csv import CSV_SERIES


def test_csv_map_includes_capacity_util():
    assert "capacity_util" in CSV_SERIES
    assert CSV_SERIES["capacity_util"][0] == "TCU"


def test_csv_map_no_business_optimism_stage1():
    assert "business_optimism" not in CSV_SERIES
