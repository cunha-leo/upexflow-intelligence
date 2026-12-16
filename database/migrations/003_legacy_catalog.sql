BEGIN;
ALTER TABLE core.portfolios
  ADD COLUMN IF NOT EXISTS legacy_portfolio_id TEXT;
ALTER TABLE core.products
  ADD COLUMN IF NOT EXISTS hotmart_product_id TEXT,
  ADD COLUMN IF NOT EXISTS legacy_product_key TEXT;
ALTER TABLE marketing.campaigns
  ADD COLUMN IF NOT EXISTS market TEXT NOT NULL DEFAULT '',
  ADD COLUMN IF NOT EXISTS legacy_status TEXT NOT NULL DEFAULT '',
  ADD COLUMN IF NOT EXISTS association_status TEXT NOT NULL DEFAULT '',
  ADD COLUMN IF NOT EXISTS legacy_catalog_synced_at TIMESTAMPTZ,
  ADD COLUMN IF NOT EXISTS legacy_ads_count INTEGER NOT NULL DEFAULT 0;
INSERT INTO core.schema_migrations(version)
  VALUES ('003_legacy_catalog') ON CONFLICT DO NOTHING;
COMMIT;
