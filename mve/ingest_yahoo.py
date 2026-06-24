"""Fetch SPX OHLCV via yfinance."""

from __future__ import annotations

from datetime import datetime, timedelta
from pathlib import Path
from typing import Any

import yfinance as yf
import yaml

from db import connect, upsert_prices
from paths import resolve_project_path


def load_config(config_path: str | Path) -> dict[str, Any]:
    with open(config_path, encoding="utf-8") as f:
        return yaml.safe_load(f)


def ingest_yahoo(config_path: str | Path, db_path: str | Path | None = None) -> int:
    cfg = load_config(config_path)
    db_path = db_path or resolve_project_path(cfg["paths"]["sqlite_db"])
    ticker = cfg["yahoo"]["ticker"]
    start = cfg["meta"]["backfill_start"]
    lag = int(cfg["yahoo"].get("release_lag_days", 1))

    df = yf.download(ticker, start=start, progress=False, auto_adjust=True)
    if df.empty:
        raise RuntimeError(f"No data returned for {ticker}")

    if isinstance(df.columns, __import__("pandas").MultiIndex):
        df.columns = df.columns.get_level_values(0)

    conn = connect(db_path)
    rows: list[tuple[Any, ...]] = []
    for idx, row in df.iterrows():
        obs_date = idx.strftime("%Y-%m-%d") if hasattr(idx, "strftime") else str(idx)[:10]
        obs_dt = datetime.strptime(obs_date, "%Y-%m-%d")
        release = (obs_dt + timedelta(days=lag)).strftime("%Y-%m-%d")
        rows.append(
            (
                obs_date,
                float(row.get("Open", row.get("open", 0)) or 0),
                float(row.get("High", row.get("high", 0)) or 0),
                float(row.get("Low", row.get("low", 0)) or 0),
                float(row.get("Close", row.get("close", 0)) or 0),
                float(row.get("Volume", row.get("volume", 0)) or 0),
                release,
            )
        )

    count = upsert_prices(conn, rows)
    conn.close()
    return count


if __name__ == "__main__":
    root = Path(__file__).resolve().parent
    n = ingest_yahoo(root / "config.yaml")
    print(f"Stored {n} price rows.")
