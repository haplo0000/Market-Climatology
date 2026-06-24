-- Audit log for DATA_SOURCES R1: price series must be L6-only.

CREATE TABLE IF NOT EXISTS layer_isolation_violations (
    violation_id        INTEGER PRIMARY KEY AUTOINCREMENT,
    detected_at         TEXT NOT NULL DEFAULT (datetime('now')),
    series_id           TEXT REFERENCES series_catalog (series_id),
    violation_type      TEXT NOT NULL,
    details             TEXT NOT NULL DEFAULT '{}',
    resolved            INTEGER NOT NULL DEFAULT 0 CHECK (resolved IN (0, 1))
);

CREATE INDEX IF NOT EXISTS idx_isolation_violations_open
    ON layer_isolation_violations (resolved, detected_at DESC);
