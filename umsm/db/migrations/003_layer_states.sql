-- Phase 2A: per-layer state estimates (L1/L2/L6 active; L3/L4/L5 stub in Step D).

CREATE TABLE IF NOT EXISTS layer_states (
    state_id            INTEGER PRIMARY KEY AUTOINCREMENT,
    layer_id            INTEGER NOT NULL CHECK (layer_id BETWEEN 1 AND 6),
    layer_code          TEXT NOT NULL CHECK (layer_code IN ('L1', 'L2', 'L3', 'L4', 'L5', 'L6')),
    as_of               TEXT NOT NULL,
    state_data          TEXT NOT NULL,
    state_confidence    REAL NOT NULL,
    staleness_hours     REAL,
    observation_ids     TEXT,
    estimator_version   TEXT NOT NULL,
    created_at          TEXT NOT NULL DEFAULT (datetime('now')),
    UNIQUE (layer_id, as_of)
);

CREATE INDEX IF NOT EXISTS idx_layer_states_layer_asof
    ON layer_states (layer_id, as_of DESC);
