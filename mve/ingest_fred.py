"""Fetch FRED series and store with conservative release-date lags."""

from __future__ import annotations

import os
from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

import requests
import yaml

from db import connect, upsert_observations
from paths import resolve_project_path


def load_config(config_path: str | Path) -> dict[str, Any]:
    with open(config_path, encoding="utf-8") as f:
        return yaml.safe_load(f)


def _release_date(obs_date: datetime, lag_days: int) -> str:
    return (obs_date + timedelta(days=lag_days)).strftime("%Y-%m-%d")


def fetch_fred_series(
    api_key: str,
    series_id: str,
    start: str,
    base_url: str,
) -> list[tuple[str, float]]:
    params = {
        "series_id": series_id,
        "api_key": api_key,
        "file_type": "json",
        "observation_start": start,
        "sort_order": "asc",
    }
    resp = requests.get(base_url, params=params, timeout=60)
    resp.raise_for_status()
    data = resp.json()
    out: list[tuple[str, float]] = []
    for obs in data.get("observations", []):
        val = obs.get("value")
        if val in (".", None, ""):
            continue
        out.append((obs["date"], float(val)))
    return out


def ingest_fred(config_path: str | Path, db_path: str | Path | None = None) -> int:
    cfg = load_config(config_path)
    api_key = os.environ.get(cfg["fred"]["api_key_env"], "")
    if not api_key:
        raise RuntimeError(
            f"Set {cfg['fred']['api_key_env']} environment variable for FRED API access."
        )

    db_path = db_path or resolve_project_path(cfg["paths"]["sqlite_db"])
    start = cfg["meta"]["backfill_start"]
    base_url = cfg["fred"]["base_url"]
    conn = connect(db_path)

    rows: list[tuple[Any, ...]] = []
    for key, meta in cfg["fred"]["series"].items():
        series_id = meta["id"]
        lag = int(meta.get("release_lag_days", 1))
        observations = fetch_fred_series(api_key, series_id, start, base_url)
        for obs_date_str, value in observations:
            obs_dt = datetime.strptime(obs_date_str, "%Y-%m-%d")
            release = _release_date(obs_dt, lag)
            rows.append((key, series_id, obs_date_str, release, value))

    count = upsert_observations(conn, rows)

    configured = set(cfg["fred"]["series"].keys())
    conn.execute(
        "DELETE FROM observations WHERE series_key NOT IN ({})".format(
            ",".join("?" for _ in configured)
        ),
        list(configured),
    )
    conn.commit()
    conn.close()
    return count


if __name__ == "__main__":
    root = Path(__file__).resolve().parent
    n = ingest_fred(root / "config.yaml")
    print(f"Stored {n} FRED observations.")
