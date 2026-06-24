-- Phase 2A primary artifact: one immutable row per calendar day.

CREATE TABLE IF NOT EXISTS system_snapshots (
    snapshot_id         TEXT PRIMARY KEY,
    snapshot_date       TEXT NOT NULL UNIQUE,
    as_of               TEXT NOT NULL,
    hypothesis_id       TEXT,
    layer_states        TEXT NOT NULL,
    interaction_graph   TEXT NOT NULL,
    staleness_map       TEXT NOT NULL,
    dissent_map         TEXT NOT NULL DEFAULT '[]',
    l5_status           TEXT NOT NULL DEFAULT 'stub',
    snapshot_version    TEXT NOT NULL DEFAULT 'v1',
    created_at          TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE INDEX IF NOT EXISTS idx_system_snapshots_date
    ON system_snapshots (snapshot_date DESC);
