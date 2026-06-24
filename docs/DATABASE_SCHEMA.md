# Database Schema Proposal — UMSM V1

**Purpose:** Proposed persistence model for observations, layer states, forecasts, outcomes, scores, interaction graph, and learning audit trail.

**Target:** PostgreSQL 16+ with TimescaleDB extension for time-series tables.

---

## Design Principles

1. **Event-sourced forecasts** — forecasts are immutable once created; outcomes and scores are appended
2. **Point-in-time integrity** — backtesting requires knowing what data was available when
3. **Provenance everywhere** — every derived value traces to raw observations
4. **Graph in relational** — interaction graph stored as edge table, not external graph DB (V1 simplicity)
5. **JSONB for layer state** — layer state schemas evolve; JSONB avoids frequent migrations
6. **Partitioned time-series** — observations and states partitioned by month

---

## Entity Relationship Overview

```mermaid
erDiagram
    DATA_SOURCES ||--o{ OBSERVATIONS : provides
    OBSERVATIONS }o--|| SERIES_CATALOG : references
    
    OBSERVATIONS ||--o{ LAYER_STATES : informs
    LAYER_STATES ||--o{ SYSTEM_SNAPSHOTS : materialized_into
    SYSTEM_SNAPSHOTS ||--o{ STATE_TRANSITION_PREDICTIONS : generates
    STATE_TRANSITION_PREDICTIONS ||--o| STATE_TRANSITION_OUTCOMES : resolves_to
    LAYER_STATES }o--|| LAYERS : belongs_to
    LAYER_STATES }o--o| REGIME_CLASSIFICATIONS : context
    
    LAYER_STATES ||--o{ LAYER_FORECASTS : generates
    LAYER_FORECASTS }o--|| LAYERS : belongs_to
    
    INTERACTION_EDGES ||--o{ INTERACTION_PREDICTIONS : produces
    LAYER_FORECASTS ||--o{ INTERACTION_PREDICTIONS : inputs
    
    LAYER_FORECASTS ||--o{ COMPOSITE_FORECASTS : composes
    INTERACTION_PREDICTIONS ||--o{ COMPOSITE_FORECASTS : modulates
    
    COMPOSITE_FORECASTS ||--o| FORECAST_OUTCOMES : resolves_to
    LAYER_FORECASTS ||--o| LAYER_OUTCOMES : resolves_to
    
    FORECAST_OUTCOMES ||--o{ FORECAST_SCORES : scored_by
    LAYER_OUTCOMES ||--o{ LAYER_SCORES : scored_by
    
    FORECAST_SCORES ||--o{ POST_MORTEMS : analyzed_in
    POST_MORTEMS ||--o{ LEARNING_CYCLES : feeds
    LEARNING_CYCLES ||--o{ LEARNING_AUDIT_LOG : produces
    
    HYPOTHESIS_VERSIONS ||--o{ COMPOSITE_FORECASTS : governs
    REGIME_CLASSIFICATIONS ||--o{ REGIME_WEIGHTS : conditions
```

---

## Core Tables

### `layers` (Reference)

Static reference table for the six model layers.

```sql
CREATE TABLE layers (
    layer_id        SMALLINT PRIMARY KEY,
    layer_code      VARCHAR(10) NOT NULL UNIQUE,  -- 'L1'..'L6'
    layer_name      VARCHAR(100) NOT NULL,
    discipline      VARCHAR(100) NOT NULL,
    description     TEXT,
    scoring_target  VARCHAR(100),                 -- primary variable for scoring
    max_weight      NUMERIC(4,3) DEFAULT 0.400,   -- regime weight cap
    created_at      TIMESTAMPTZ DEFAULT NOW()
);

-- Seed data
INSERT INTO layers (layer_id, layer_code, layer_name, discipline, scoring_target, max_weight) VALUES
(1, 'L1', 'Money & Credit',       'Central Banking',          'hy_oas_change',    0.400),
(2, 'L2', 'Macroeconomics',       'Economics',                'gdp_direction',    0.400),
(3, 'L3', 'Psychology',           'Behavioral Economics',     'sentiment_change', 0.400),
(4, 'L4', 'Companies',            'Fundamental Analysis',     'earnings_revision',0.400),
(5, 'L5', 'Quantitative',         'Quantitative Finance',     'cross_layer_coherence', 0.400),
(6, 'L6', 'Technical',            'Technical Analysis',       'price_direction',  0.250);
```

-- Seed 5 regimes in regime_weights (equal weights initially; L5+L6 combined cap enforced at application layer)
-- Regimes: liquidity_expansion, liquidity_contraction, growth_expansion, growth_contraction, dislocation

---

### `data_sources` (Reference)

```sql
CREATE TABLE data_sources (
    source_id       VARCHAR(50) PRIMARY KEY,       -- 'fred', 'yahoo', 'fmp'
    source_name     VARCHAR(100) NOT NULL,
    base_url        TEXT,
    api_key_required BOOLEAN DEFAULT FALSE,
    license_notes   TEXT,
    layer_ids       SMALLINT[] NOT NULL,           -- which layers this serves
    tier            SMALLINT DEFAULT 0,            -- T0, T1, T2, T3
    active          BOOLEAN DEFAULT TRUE,
    created_at      TIMESTAMPTZ DEFAULT NOW()
);
```

---

### `series_catalog` (Reference)

Catalog of all data series ingested.

```sql
CREATE TABLE series_catalog (
    series_id       VARCHAR(100) PRIMARY KEY,      -- 'FRED:DFF', 'YAHOO:^GSPC'
    source_id       VARCHAR(50) NOT NULL REFERENCES data_sources(source_id),
    primary_layer_id SMALLINT NOT NULL REFERENCES layers(layer_id),
    series_name     VARCHAR(200) NOT NULL,
    frequency       VARCHAR(20) NOT NULL,          -- 'daily', 'weekly', 'monthly', 'quarterly'
    unit            VARCHAR(50),
    transform       VARCHAR(50),                   -- 'level', 'yoy_change', 'diff'
    is_price_series BOOLEAN DEFAULT FALSE,         -- TRUE only for L6-eligible series
    staleness_warning_hours  INT,
    staleness_invalid_hours  INT,
    active          BOOLEAN DEFAULT TRUE,
    created_at      TIMESTAMPTZ DEFAULT NOW(),
    CONSTRAINT chk_price_l6_only CHECK (NOT is_price_series OR primary_layer_id = 6)
);
```

### `series_layer_map` (Many-to-Many)

Allows a series to inform multiple layers with explicit role.

```sql
CREATE TABLE series_layer_map (
    series_id       VARCHAR(100) NOT NULL REFERENCES series_catalog(series_id),
    layer_id        SMALLINT NOT NULL REFERENCES layers(layer_id),
    role            VARCHAR(20) NOT NULL,          -- 'primary', 'context'
    created_at      TIMESTAMPTZ DEFAULT NOW(),
    PRIMARY KEY (series_id, layer_id, role)
);
```

**Rule:** `is_price_series = TRUE` only when `primary_layer_id = 6`. L5 has no series at Phase 2.

---

### `observations` (Time-Series, Partitioned)

Raw and normalized data observations. TimescaleDB hypertable.

```sql
CREATE TABLE observations (
    observation_id  BIGSERIAL,
    series_id       VARCHAR(100) NOT NULL REFERENCES series_catalog(series_id),
    observation_date DATE NOT NULL,              -- date the data pertains to
    release_date    TIMESTAMPTZ NOT NULL,        -- when data became available
    value           NUMERIC NOT NULL,
    revision_number SMALLINT DEFAULT 0,
    superseded_by   BIGINT,                      -- FK to newer revision
    ingestion_id    UUID NOT NULL,
    ingested_at     TIMESTAMPTZ DEFAULT NOW(),
    quality_flags   JSONB DEFAULT '{}',            -- {missing: false, outlier: false, ...}
    
    PRIMARY KEY (observation_id, observation_date)
);

-- Convert to hypertable (TimescaleDB)
SELECT create_hypertable('observations', 'observation_date',
    chunk_time_interval => INTERVAL '1 month');

CREATE INDEX idx_obs_series_date ON observations (series_id, observation_date DESC);
CREATE INDEX idx_obs_release ON observations (release_date);
CREATE INDEX idx_obs_ingestion ON observations (ingestion_id);
```

**Point-in-time query pattern:**

```sql
-- What was known about series X as of date D?
SELECT DISTINCT ON (observation_date)
    observation_date, value, release_date
FROM observations
WHERE series_id = 'FRED:DFF'
  AND release_date <= '2024-06-01T00:00:00Z'
  AND superseded_by IS NULL
ORDER BY observation_date DESC, revision_number DESC;
```

---

### `ingestion_log` (Audit)

```sql
CREATE TABLE ingestion_log (
    ingestion_id    UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    source_id       VARCHAR(50) NOT NULL REFERENCES data_sources(source_id),
    started_at      TIMESTAMPTZ NOT NULL,
    completed_at    TIMESTAMPTZ,
    status          VARCHAR(20) NOT NULL,        -- 'running', 'success', 'partial', 'failed'
    records_fetched INT DEFAULT 0,
    records_stored  INT DEFAULT 0,
    errors          JSONB DEFAULT '[]',
    metadata        JSONB DEFAULT '{}'
);
```

---

### `regime_classifications` (Time-Series)

```sql
CREATE TABLE regime_classifications (
    classification_id BIGSERIAL PRIMARY KEY,
    classified_at   TIMESTAMPTZ NOT NULL,
    regime_code     VARCHAR(30) NOT NULL,        -- 'liquidity_expansion', etc.
    confidence      NUMERIC(4,3) NOT NULL,
    contributing_factors JSONB NOT NULL,         -- which indicators drove classification
    layer_states_snapshot JSONB,               -- layer states at classification time
    created_at      TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_regime_date ON regime_classifications (classified_at DESC);
```

---

### `layer_states` (Time-Series, Partitioned)

Estimated subsystem state per layer per snapshot.

```sql
CREATE TABLE layer_states (
    state_id        BIGSERIAL,
    layer_id        SMALLINT NOT NULL REFERENCES layers(layer_id),
    as_of           TIMESTAMPTZ NOT NULL,
    state_data      JSONB NOT NULL,              -- full LayerState schema
    state_confidence NUMERIC(4,3) NOT NULL,
    staleness_hours NUMERIC(8,2),
    regime_id       BIGINT REFERENCES regime_classifications(classification_id),
    observation_ids BIGINT[],                    -- which observations informed this state
    estimator_version VARCHAR(20) NOT NULL,      -- 'v1-rules', 'v2-ml', etc.
    created_at      TIMESTAMPTZ DEFAULT NOW(),
    
    PRIMARY KEY (state_id, as_of)
);

SELECT create_hypertable('layer_states', 'as_of',
    chunk_time_interval => INTERVAL '1 month');

CREATE INDEX idx_state_layer ON layer_states (layer_id, as_of DESC);
```

**`state_data` JSONB example (L1):**

```json
{
  "policy_stance": "restrictive",
  "policy_direction": "tightening",
  "credit_cycle_phase": "late_cycle",
  "liquidity_conditions": -0.3,
  "financial_conditions": -0.45,
  "yield_curve_shape": "inverted",
  "debt_growth_rate": 0.02,
  "systemic_risk_score": 0.35
}
```

---

### `system_snapshots` (Daily Materialized — Primary Artifact)

One row per calendar day. Immutable once written for that date.

```sql
CREATE TABLE system_snapshots (
    snapshot_id       UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    snapshot_date     DATE NOT NULL UNIQUE,
    as_of             TIMESTAMPTZ NOT NULL,
    regime_id         BIGINT REFERENCES regime_classifications(classification_id),
    hypothesis_id     VARCHAR(30) REFERENCES hypothesis_versions(hypothesis_id),
    layer_states      JSONB NOT NULL,              -- all 6 layer states (L5 stub or active)
    interaction_graph JSONB NOT NULL,              -- edges + weights at snapshot time
    staleness_map     JSONB NOT NULL,              -- per-layer staleness + flags
    dissent_map       JSONB NOT NULL DEFAULT '[]',
    l5_status         VARCHAR(20) NOT NULL,        -- 'stub', 'active'
    snapshot_version  VARCHAR(20) NOT NULL DEFAULT 'v1',
    created_at        TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_snapshots_date ON system_snapshots (snapshot_date DESC);
```

**`layer_states` JSONB:** array of `{layer_id, state_id, state_data, confidence, staleness_hours}`.

---

### `state_transition_predictions` (System Loop)

```sql
CREATE TABLE state_transition_predictions (
    prediction_id     UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    snapshot_id       UUID NOT NULL REFERENCES system_snapshots(snapshot_id),
    edge_id           VARCHAR(30) NOT NULL REFERENCES interaction_edges(edge_id),
    source_field      VARCHAR(100) NOT NULL,
    target_field      VARCHAR(100) NOT NULL,
    predicted_from    VARCHAR(100) NOT NULL,
    predicted_to      VARCHAR(100) NOT NULL,
    lag_min_days      INT NOT NULL,
    lag_max_days      INT NOT NULL,
    confidence        NUMERIC(4,3) NOT NULL,
    outcome_recorded  BOOLEAN DEFAULT FALSE,
    created_at        TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_stp_pending ON state_transition_predictions (lag_max_days)
    WHERE outcome_recorded = FALSE;
```

### `state_transition_outcomes`

```sql
CREATE TABLE state_transition_outcomes (
    outcome_id        UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    prediction_id     UUID NOT NULL REFERENCES state_transition_predictions(prediction_id),
    recorded_at       TIMESTAMPTZ NOT NULL,
    realized_to       VARCHAR(100),
    transition_hit    NUMERIC(3,2),               -- 0.0, 0.5, 1.0
    timing_score      NUMERIC(4,3),
    realized_data     JSONB NOT NULL,
    created_at        TIMESTAMPTZ DEFAULT NOW()
);
```

### `system_loop_scores`

```sql
CREATE TABLE system_loop_scores (
    score_id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    prediction_id     UUID REFERENCES state_transition_predictions(prediction_id),
    edge_id           VARCHAR(30) REFERENCES interaction_edges(edge_id),
    score_type        VARCHAR(30) NOT NULL,        -- 'transition', 'timing', 'system_composite'
    score_value       NUMERIC(6,4) NOT NULL,
    regime_code       VARCHAR(30),
    scored_at         TIMESTAMPTZ DEFAULT NOW()
);
```

---

### `hypothesis_versions` (Reference)

```sql
CREATE TABLE hypothesis_versions (
    hypothesis_id   VARCHAR(30) PRIMARY KEY,     -- 'H-linear', 'H-feedback'
    version         INT NOT NULL,
    description     TEXT NOT NULL,
    structure       JSONB NOT NULL,              -- graph definition
    active          BOOLEAN DEFAULT FALSE,
    created_at      TIMESTAMPTZ DEFAULT NOW(),
    activated_at    TIMESTAMPTZ,
    deactivated_at  TIMESTAMPTZ
);
```

---

### `interaction_edges` (Graph)

```sql
CREATE TABLE interaction_edges (
    edge_id         VARCHAR(30) PRIMARY KEY,     -- 'L1→L2', 'L6→L3'
    source_layer_id SMALLINT NOT NULL REFERENCES layers(layer_id),
    target_layer_id SMALLINT NOT NULL REFERENCES layers(layer_id),
    interaction_type VARCHAR(20) NOT NULL,       -- 'causal', 'feedback', 'correlational', 'hypothesized'
    weight          NUMERIC(5,4) NOT NULL DEFAULT 0.0,
    weight_confidence NUMERIC(4,3) NOT NULL DEFAULT 0.1,
    lag_min_days    INT,
    lag_max_days    INT,
    evidence_count  INT DEFAULT 0,
    hypothesis_id   VARCHAR(30) REFERENCES hypothesis_versions(hypothesis_id),
    active          BOOLEAN DEFAULT TRUE,
    created_at      TIMESTAMPTZ DEFAULT NOW(),
    updated_at      TIMESTAMPTZ DEFAULT NOW(),
    
    UNIQUE (source_layer_id, target_layer_id, hypothesis_id)
);
```

---

### `regime_weights` (Configuration)

```sql
CREATE TABLE regime_weights (
    regime_code     VARCHAR(30) NOT NULL,
    layer_id        SMALLINT NOT NULL REFERENCES layers(layer_id),
    weight          NUMERIC(4,3) NOT NULL,
    evidence_count  INT DEFAULT 0,
    updated_at      TIMESTAMPTZ DEFAULT NOW(),
    
    PRIMARY KEY (regime_code, layer_id)
);
```

---

## Forecast Lifecycle Tables

### `layer_forecasts`

```sql
CREATE TABLE layer_forecasts (
    forecast_id     UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    layer_id        SMALLINT NOT NULL REFERENCES layers(layer_id),
    state_id        BIGINT NOT NULL,
    snapshot_id     UUID REFERENCES system_snapshots(snapshot_id),
    forecast_date   TIMESTAMPTZ NOT NULL,
    horizon         VARCHAR(10) NOT NULL,
    horizon_end     TIMESTAMPTZ NOT NULL,
    target          VARCHAR(50) NOT NULL,
    forecast_data   JSONB NOT NULL,
    confidence      NUMERIC(4,3) NOT NULL,
    estimator_version VARCHAR(20) NOT NULL,
    outcome_recorded BOOLEAN DEFAULT FALSE,
    created_at      TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_lf_layer ON layer_forecasts (layer_id, forecast_date DESC);
CREATE INDEX idx_lf_pending ON layer_forecasts (horizon_end)
    WHERE outcome_recorded = FALSE;
```

### `interaction_predictions`

```sql
CREATE TABLE interaction_predictions (
    prediction_id   UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    forecast_id     UUID NOT NULL,               -- composite forecast this belongs to
    edge_id         VARCHAR(30) NOT NULL REFERENCES interaction_edges(edge_id),
    predicted_effect NUMERIC NOT NULL,
    effect_confidence NUMERIC(4,3) NOT NULL,
    created_at      TIMESTAMPTZ DEFAULT NOW()
);
```

### `composite_forecasts`

```sql
CREATE TABLE composite_forecasts (
    composite_id    UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    snapshot_id     UUID NOT NULL REFERENCES system_snapshots(snapshot_id),
    forecast_date   TIMESTAMPTZ NOT NULL,
    horizon         VARCHAR(10) NOT NULL,
    horizon_end     TIMESTAMPTZ NOT NULL,
    target          VARCHAR(50) NOT NULL,        -- 'SPX', 'TLT', 'VIX'
    hypothesis_id   VARCHAR(30) NOT NULL REFERENCES hypothesis_versions(hypothesis_id),
    regime_id       BIGINT REFERENCES regime_classifications(classification_id),
    forecast_data   JSONB NOT NULL,              -- distribution, direction, magnitude
    layer_contributions JSONB NOT NULL,          -- per-layer weights and signals
    dissent_score   NUMERIC(4,3) NOT NULL,
    confidence      NUMERIC(4,3) NOT NULL,
    outcome_recorded BOOLEAN DEFAULT FALSE,
    created_at      TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_cf_pending ON composite_forecasts (horizon_end)
    WHERE outcome_recorded = FALSE;
CREATE INDEX idx_cf_date ON composite_forecasts (forecast_date DESC);
```

**`forecast_data` JSONB example:**

```json
{
  "direction": "bearish",
  "direction_probability": 0.62,
  "magnitude_range": [-0.05, -0.01],
  "magnitude_midpoint": -0.03,
  "distribution": {
    "type": "normal",
    "mean": -0.03,
    "std": 0.02
  }
}
```

**`layer_contributions` JSONB example:**

```json
[
  {"layer_id": 1, "signal": "bearish", "weight": 0.18, "confidence": 0.75},
  {"layer_id": 2, "signal": "bearish", "weight": 0.20, "confidence": 0.65},
  {"layer_id": 3, "signal": "neutral", "weight": 0.15, "confidence": 0.50},
  {"layer_id": 4, "signal": "bearish", "weight": 0.17, "confidence": 0.60},
  {"layer_id": 5, "signal": "bearish", "weight": 0.15, "confidence": 0.55},
  {"layer_id": 6, "signal": "bullish", "weight": 0.15, "confidence": 0.45}
]
```

---

## Outcome & Scoring Tables

### `forecast_outcomes`

```sql
CREATE TABLE forecast_outcomes (
    outcome_id      UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    composite_id    UUID NOT NULL REFERENCES composite_forecasts(composite_id),
    recorded_at     TIMESTAMPTZ NOT NULL,
    realized_data   JSONB NOT NULL,              -- actual direction, magnitude, path
    regime_at_outcome BIGINT REFERENCES regime_classifications(classification_id),
    regime_changed  BOOLEAN DEFAULT FALSE,
    created_at      TIMESTAMPTZ DEFAULT NOW()
);
```

### `layer_outcomes`

```sql
CREATE TABLE layer_outcomes (
    outcome_id      UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    forecast_id     UUID NOT NULL REFERENCES layer_forecasts(forecast_id),
    recorded_at     TIMESTAMPTZ NOT NULL,
    realized_data   JSONB NOT NULL,
    created_at      TIMESTAMPTZ DEFAULT NOW()
);
```

### `forecast_scores`

```sql
CREATE TABLE forecast_scores (
    score_id        UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    composite_id    UUID NOT NULL REFERENCES composite_forecasts(composite_id),
    outcome_id      UUID NOT NULL REFERENCES forecast_outcomes(outcome_id),
    score_type      VARCHAR(30) NOT NULL,        -- 'directional', 'calibration', 'composite'
    score_value     NUMERIC(6,4) NOT NULL,
    score_components JSONB NOT NULL,            -- breakdown by component
    regime_code     VARCHAR(30),
    scored_at       TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_scores_composite ON forecast_scores (composite_id);
CREATE INDEX idx_scores_type ON forecast_scores (score_type, scored_at DESC);
```

### `layer_scores`

```sql
CREATE TABLE layer_scores (
    score_id        UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    forecast_id     UUID NOT NULL REFERENCES layer_forecasts(forecast_id),
    outcome_id      UUID NOT NULL REFERENCES layer_outcomes(outcome_id),
    layer_id        SMALLINT NOT NULL REFERENCES layers(layer_id),
    score_type      VARCHAR(30) NOT NULL,
    score_value     NUMERIC(6,4) NOT NULL,
    score_components JSONB NOT NULL,
    surprise_bonus  NUMERIC(4,3) DEFAULT 0.0,
    regime_code     VARCHAR(30),
    scored_at       TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_lscores_layer ON layer_scores (layer_id, scored_at DESC);
```

### `interaction_scores`

```sql
CREATE TABLE interaction_scores (
    score_id        UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    prediction_id   UUID NOT NULL REFERENCES interaction_predictions(prediction_id),
    edge_id         VARCHAR(30) NOT NULL REFERENCES interaction_edges(edge_id),
    interaction_hit BOOLEAN NOT NULL,
    score_value     NUMERIC(6,4) NOT NULL,
    scored_at       TIMESTAMPTZ DEFAULT NOW()
);
```

---

## Learning & Post-Mortem Tables

### `post_mortems`

```sql
CREATE TABLE post_mortems (
    postmortem_id   UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    composite_id    UUID NOT NULL REFERENCES composite_forecasts(composite_id),
    best_layer_id   SMALLINT REFERENCES layers(layer_id),
    worst_layer_id  SMALLINT REFERENCES layers(layer_id),
    best_interaction VARCHAR(30) REFERENCES interaction_edges(edge_id),
    worst_interaction VARCHAR(30) REFERENCES interaction_edges(edge_id),
    summary         TEXT NOT NULL,
    key_lesson      TEXT,
    dissent_was_appropriate BOOLEAN,
    attribution_data JSONB NOT NULL,
    created_at      TIMESTAMPTZ DEFAULT NOW()
);
```

### `learning_cycles`

```sql
CREATE TABLE learning_cycles (
    cycle_id        UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    loop_type       VARCHAR(20) NOT NULL,        -- 'system', 'output'
    started_at      TIMESTAMPTZ NOT NULL,
    completed_at    TIMESTAMPTZ,
    postmortems_processed INT NOT NULL,
    changes_proposed INT DEFAULT 0,
    changes_applied INT DEFAULT 0,
    changes_rejected INT DEFAULT 0,
    validation_score_before NUMERIC(6,4),
    validation_score_after  NUMERIC(6,4),
    summary         TEXT,
    created_at      TIMESTAMPTZ DEFAULT NOW()
);
```

### `learning_audit_log`

```sql
CREATE TABLE learning_audit_log (
    log_id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    cycle_id        UUID NOT NULL REFERENCES learning_cycles(cycle_id),
    change_type     VARCHAR(30) NOT NULL,        -- 'calibration', 'weight', 'regime', 'structural'
    entity_id       VARCHAR(50) NOT NULL,        -- edge_id, layer_id, regime_code, hypothesis_id
    old_value       JSONB NOT NULL,
    new_value       JSONB NOT NULL,
    evidence_count  INT NOT NULL,
    auto_applied    BOOLEAN NOT NULL,
    approved_by     VARCHAR(100),
    created_at      TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX idx_audit_entity ON learning_audit_log (entity_id, created_at DESC);
```

### `structural_change_proposals`

```sql
CREATE TABLE structural_change_proposals (
    proposal_id     UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    cycle_id        UUID REFERENCES learning_cycles(cycle_id),
    change_type     VARCHAR(30) NOT NULL,
    description     TEXT NOT NULL,
    evidence        JSONB NOT NULL,
    expected_impact TEXT,
    risk_assessment TEXT,
    status          VARCHAR(20) NOT NULL DEFAULT 'proposed',
    proposed_at     TIMESTAMPTZ DEFAULT NOW(),
    reviewed_by     VARCHAR(100),
    reviewed_at     TIMESTAMPTZ,
    review_notes    TEXT
);
```

---

## Calibration Tables

### `calibration_params`

```sql
CREATE TABLE calibration_params (
    layer_id        SMALLINT NOT NULL REFERENCES layers(layer_id),
    calibration_factor NUMERIC(4,3) NOT NULL DEFAULT 1.0,
    calibration_error  NUMERIC(6,4),
    sample_count    INT DEFAULT 0,
    updated_at      TIMESTAMPTZ DEFAULT NOW(),
    
    PRIMARY KEY (layer_id)
);
```

### `calibration_bins`

```sql
CREATE TABLE calibration_bins (
    layer_id        SMALLINT NOT NULL REFERENCES layers(layer_id),
    bin_lower       NUMERIC(3,2) NOT NULL,
    bin_upper       NUMERIC(3,2) NOT NULL,
    stated_count    INT DEFAULT 0,
    correct_count   INT DEFAULT 0,
    actual_accuracy NUMERIC(4,3),
    updated_at      TIMESTAMPTZ DEFAULT NOW(),
    
    PRIMARY KEY (layer_id, bin_lower)
);
```

---

## Views (Convenience)

### `v_latest_system_snapshot`

```sql
CREATE VIEW v_latest_system_snapshot AS
SELECT *
FROM system_snapshots
ORDER BY snapshot_date DESC
LIMIT 1;
```

### `v_latest_layer_states`

```sql
CREATE VIEW v_latest_layer_states AS
SELECT DISTINCT ON (layer_id)
    layer_id, as_of, state_data, state_confidence, staleness_hours, regime_id
FROM layer_states
ORDER BY layer_id, as_of DESC;
```

### `v_pending_forecasts`

```sql
CREATE VIEW v_pending_forecasts AS
SELECT composite_id, forecast_date, horizon, horizon_end, target, confidence, dissent_score
FROM composite_forecasts
WHERE outcome_recorded = FALSE
  AND horizon_end <= NOW()
ORDER BY horizon_end;
```

### `v_layer_performance`

```sql
CREATE VIEW v_layer_performance AS
SELECT
    ls.layer_id,
    l.layer_name,
    ls.regime_code,
    COUNT(*) AS total_scores,
    AVG(ls.score_value) AS avg_score,
    AVG(CASE WHEN ls.score_type = 'directional' THEN ls.score_value END) AS avg_directional,
    AVG(ls.surprise_bonus) AS avg_surprise
FROM layer_scores ls
JOIN layers l ON l.layer_id = ls.layer_id
GROUP BY ls.layer_id, l.layer_name, ls.regime_code;
```

---

## Index Strategy

| Table | Index | Purpose |
|-------|-------|---------|
| observations | (series_id, observation_date DESC) | Layer state estimation |
| observations | (release_date) | Point-in-time queries |
| system_snapshots | (snapshot_date DESC) | Primary artifact retrieval |
| state_transition_predictions | pending outcomes | System loop tracking |
| composite_forecasts | (horizon_end) WHERE not recorded | Outcome tracking |
| layer_scores | (layer_id, scored_at DESC) | Performance analysis |
| learning_audit_log | (entity_id, created_at DESC) | Rollback queries |

---

## Storage Estimates (Year 1)

| Table | Rows/Year | Avg Row Size | Annual Size |
|-------|-----------|-------------|-------------|
| observations | ~500K | 100 B | ~50 MB |
| system_snapshots | ~365 | 5 KB | ~2 MB |
| state_transition_predictions | ~5,000 | 500 B | ~2.5 MB |
| layer_states | ~2,200 (6 layers × 365) | 2 KB | ~4 MB |
| layer_forecasts | ~6,600 (6 × 3 horizons × 365) | 1 KB | ~7 MB |
| composite_forecasts | ~1,100 (3 horizons × 365) | 2 KB | ~2 MB |
| forecast_scores | ~1,100 | 500 B | ~0.5 MB |
| post_mortems | ~1,100 | 1 KB | ~1 MB |
| learning_audit_log | ~500 | 500 B | ~0.25 MB |
| **Total** | | | **~65 MB** |

Negligible for PostgreSQL. No scaling concerns in Year 1.

---

## Migration Strategy

```
migrations/
├── 001_create_extensions.sql
├── 002_create_reference_tables.sql
├── 003_create_observations.sql
├── 004_create_layer_states.sql
├── 005_create_regime.sql
├── 006_create_system_snapshots.sql      -- primary artifact
├── 007_create_interaction_graph.sql
├── 008_create_state_transitions.sql     -- system loop tables
├── 009_create_forecasts.sql
├── 010_create_outcomes.sql
├── 011_create_scoring.sql
├── 012_create_learning.sql
├── 013_create_calibration.sql
├── 014_create_views.sql
└── 015_seed_data.sql                    -- 5 regimes, seed edges, regime_weights
```

---

## Schema Weaknesses & Future Considerations

| Weakness | Impact | Future Mitigation |
|----------|--------|-------------------|
| JSONB layer state (no strict schema enforcement) | Invalid state data possible | Add CHECK constraints or validation layer in application |
| No multi-instrument support | SPX only in V1 | Add `instrument_id` to forecasts (Phase 4+) |
| Graph in relational tables | Complex graph queries slow at scale | Migrate to Neo4j if > 100 edges with complex traversals |
| No data versioning for layer estimators | Can't replay with old estimator | Add `estimator_version` to audit replay (included) |
| Single hypothesis active | A/B testing requires shadow table or flag | Add `shadow_mode` boolean to composite_forecasts |
| No real-time streaming | Daily batch only | Add NOTIFY/LISTEN or queue for intraday (Phase 5+) |

---

## Backup & Retention

| Data | Retention | Rationale |
|------|-----------|-----------|
| observations | Indefinite | Historical analysis |
| layer_states | Indefinite | State history for learning |
| forecasts + outcomes | Indefinite | Core research data |
| scores + post_mortems | Indefinite | Learning input |
| learning_audit_log | Indefinite | Rollback capability |
| ingestion_log | 1 year | Operational; not research-critical |

Daily PostgreSQL backups. Point-in-time recovery enabled.
