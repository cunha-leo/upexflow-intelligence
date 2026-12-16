BEGIN;
CREATE TABLE IF NOT EXISTS marketing.external_daily_aggregates (
  source_db TEXT NOT NULL CHECK (source_db IN ('mapa_analytics','trade_analytics','pressopen_analytics')),
  campaign_key TEXT NOT NULL CHECK (length(campaign_key) BETWEEN 1 AND 120),
  event_day DATE NOT NULL,
  page_view_visits INTEGER NOT NULL DEFAULT 0 CHECK (page_view_visits>=0),
  cta_visits INTEGER NOT NULL DEFAULT 0 CHECK (cta_visits>=0),
  checkout_visits INTEGER NOT NULL DEFAULT 0 CHECK (checkout_visits>=0),
  scroll_25_visits INTEGER NOT NULL DEFAULT 0 CHECK (scroll_25_visits>=0),
  app_interest_visits INTEGER NOT NULL DEFAULT 0 CHECK (app_interest_visits>=0),
  events_total INTEGER NOT NULL DEFAULT 0 CHECK (events_total>=0),
  max_event_at TIMESTAMPTZ,
  synced_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
  PRIMARY KEY (source_db,campaign_key,event_day)
);
CREATE INDEX IF NOT EXISTS idx_external_daily_recent
  ON marketing.external_daily_aggregates(event_day DESC,source_db);
INSERT INTO core.schema_migrations(version)
VALUES ('006_external_daily_aggregates') ON CONFLICT DO NOTHING;
COMMIT;
