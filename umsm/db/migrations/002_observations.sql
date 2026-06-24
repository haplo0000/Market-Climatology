-- Phase 2A: point-in-time observations (populated in Step C).

CREATE TABLE IF NOT EXISTS observations (
    observation_id      INTEGER PRIMARY KEY AUTOINCREMENT,
    series_id           TEXT NOT NULL REFERENCES series_catalog (series_id),
    observation_date    TEXT NOT NULL,
    release_date        TEXT NOT NULL,
    value               REAL NOT NULL,
    revision_number     INTEGER NOT NULL DEFAULT 0,
    superseded_by       INTEGER REFERENCES observations (observation_id),
    ingestion_id        TEXT,
    ingested_at         TEXT NOT NULL DEFAULT (datetime('now')),
    quality_flags       TEXT NOT NULL DEFAULT '{}',
    UNIQUE (series_id, observation_date, revision_number)
);

CREATE INDEX IF NOT EXISTS idx_obs_series_date
    ON observations (series_id, observation_date DESC);

CREATE INDEX IF NOT EXISTS idx_obs_release
    ON observations (release_date);

CREATE INDEX IF NOT EXISTS idx_obs_ingestion
    ON observations (ingestion_id);
