-- Phase 2B Stage 1: primary vs context role for L3 series (DATA_SOURCES R4).

ALTER TABLE series_catalog
ADD COLUMN layer_role TEXT NOT NULL DEFAULT 'primary'
    CHECK (layer_role IN ('primary', 'context'));
