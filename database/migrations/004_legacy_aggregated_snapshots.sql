BEGIN;
CREATE TABLE IF NOT EXISTS marketing.legacy_scope_snapshots (
  id BIGSERIAL PRIMARY KEY,
  campaign_key TEXT NOT NULL,
  window_since TIMESTAMPTZ NOT NULL,
  window_days INTEGER NOT NULL CHECK(window_days IN (1,3,7,14)),
  generated_at TIMESTAMPTZ,
  saved_at TIMESTAMPTZ,
  summary JSONB NOT NULL DEFAULT '{}'::jsonb,
  by_day JSONB NOT NULL DEFAULT '[]'::jsonb,
  radar JSONB NOT NULL DEFAULT '{}'::jsonb,
  imported_at TIMESTAMPTZ NOT NULL DEFAULT now(),
  UNIQUE(campaign_key,window_since,window_days)
);
CREATE INDEX IF NOT EXISTS idx_legacy_scope_snapshots_campaign
  ON marketing.legacy_scope_snapshots(campaign_key,saved_at DESC);
INSERT INTO core.schema_migrations(version)
VALUES ('004_legacy_aggregated_snapshots') ON CONFLICT DO NOTHING;
COMMIT;
