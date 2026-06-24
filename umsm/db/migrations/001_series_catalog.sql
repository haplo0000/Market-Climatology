-- Phase 2A: series reference catalog (L1/L2/L6 ingest scope in Step C).

CREATE TABLE IF NOT EXISTS series_catalog (
    series_id           TEXT PRIMARY KEY,
    source_id           TEXT NOT NULL,
    fred_id             TEXT,
    yahoo_ticker        TEXT,
    primary_layer_id    INTEGER NOT NULL CHECK (primary_layer_id BETWEEN 1 AND 6),
    primary_layer_code  TEXT NOT NULL CHECK (primary_layer_code IN ('L1', 'L2', 'L3', 'L4', 'L5', 'L6')),
    series_name         TEXT NOT NULL,
    frequency           TEXT NOT NULL,
    release_lag_days    INTEGER NOT NULL DEFAULT 1,
    is_price_series     INTEGER NOT NULL DEFAULT 0 CHECK (is_price_series IN (0, 1)),
    active              INTEGER NOT NULL DEFAULT 1 CHECK (active IN (0, 1)),
    created_at          TEXT NOT NULL DEFAULT (datetime('now')),
    CHECK (NOT is_price_series OR primary_layer_id = 6)
);

CREATE INDEX IF NOT EXISTS idx_series_catalog_layer
    ON series_catalog (primary_layer_id);

CREATE INDEX IF NOT EXISTS idx_series_catalog_price
    ON series_catalog (is_price_series)
    WHERE is_price_series = 1;
