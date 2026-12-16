BEGIN;
CREATE TABLE IF NOT EXISTS marketing.commerce_notifications(
  id BIGSERIAL PRIMARY KEY,
  provider TEXT NOT NULL DEFAULT 'hotmart' CHECK (provider='hotmart'),
  delivery_digest TEXT NOT NULL UNIQUE CHECK (length(delivery_digest)=64),
  transaction_digest TEXT NOT NULL CHECK (length(transaction_digest)=64),
  product_external_id TEXT NOT NULL CHECK (product_external_id ~ '^[0-9]{1,24}$'),
  event_type TEXT NOT NULL,
  campaign_id BIGINT REFERENCES marketing.campaigns(id),
  attribution_state TEXT NOT NULL DEFAULT 'unattributed',
  received_at TIMESTAMPTZ NOT NULL DEFAULT now()
);
CREATE INDEX IF NOT EXISTS idx_commerce_product_event
  ON marketing.commerce_notifications(product_external_id,event_type,received_at DESC);
INSERT INTO core.schema_migrations(version)
VALUES ('005_hotmart_notifications') ON CONFLICT DO NOTHING;
COMMIT;
