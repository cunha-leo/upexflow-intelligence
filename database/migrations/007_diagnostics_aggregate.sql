BEGIN;
CREATE SCHEMA IF NOT EXISTS diagnostics;
CREATE TABLE IF NOT EXISTS diagnostics.aggregate_snapshots(
  snapshot_key TEXT PRIMARY KEY CHECK(snapshot_key='global'),
  summary JSONB NOT NULL DEFAULT '{}'::jsonb,
  generated_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  CHECK (jsonb_typeof(summary)='object')
);
INSERT INTO core.schema_migrations(version) VALUES('007_diagnostics_aggregate') ON CONFLICT DO NOTHING;
COMMIT;
