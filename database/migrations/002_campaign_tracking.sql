BEGIN;
CREATE TABLE IF NOT EXISTS core.schema_migrations(
  version TEXT PRIMARY KEY,
  applied_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
INSERT INTO core.schema_migrations(version) VALUES ('001_initial') ON CONFLICT DO NOTHING;

ALTER TABLE marketing.campaigns
  ADD COLUMN IF NOT EXISTS landing_url TEXT NOT NULL DEFAULT '',
  ADD COLUMN IF NOT EXISTS checkout_url TEXT NOT NULL DEFAULT '',
  ADD COLUMN IF NOT EXISTS meta_campaign_id TEXT NOT NULL DEFAULT '',
  ADD COLUMN IF NOT EXISTS hotmart_product_id TEXT NOT NULL DEFAULT '',
  ADD COLUMN IF NOT EXISTS hotmart_offer_id TEXT NOT NULL DEFAULT '',
  ADD COLUMN IF NOT EXISTS utm_campaign TEXT NOT NULL DEFAULT '',
  ADD COLUMN IF NOT EXISTS status TEXT NOT NULL DEFAULT 'draft';

CREATE TABLE IF NOT EXISTS marketing.tracking_events(
  event_id UUID PRIMARY KEY,
  campaign_id BIGINT NOT NULL REFERENCES marketing.campaigns(id),
  session_id TEXT NOT NULL,
  event_type TEXT NOT NULL,
  occurred_at TIMESTAMPTZ NOT NULL,
  consent_state TEXT NOT NULL DEFAULT 'unknown',
  properties JSONB NOT NULL DEFAULT '{}'::jsonb,
  received_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_tracking_campaign_time
  ON marketing.tracking_events(campaign_id,occurred_at DESC);

INSERT INTO core.schema_migrations(version) VALUES ('002_campaign_tracking') ON CONFLICT DO NOTHING;
COMMIT;
