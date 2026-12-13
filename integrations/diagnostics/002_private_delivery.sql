-- HUB07: private access and durable retries (existing PostgreSQL database).
BEGIN;
ALTER TABLE upex_diagnostics.submissions
 ADD COLUMN IF NOT EXISTS download_token_hash CHAR(64),
 ADD COLUMN IF NOT EXISTS token_expires_at TIMESTAMPTZ,
 ADD COLUMN IF NOT EXISTS analysis_attempts INTEGER NOT NULL DEFAULT 0,
 ADD COLUMN IF NOT EXISTS next_analysis_at TIMESTAMPTZ NOT NULL DEFAULT NOW();
ALTER TABLE upex_diagnostics.outbox
 ADD COLUMN IF NOT EXISTS delivery_token_hash CHAR(64);
COMMIT;
