-- HUB07 QA ONLY: prepare a registry on the existing PostgreSQL server.
-- Not applied. Confirm target database, roles, retention policy and backups first.
-- Never reuse MAPA/Trade product-scoped analyst credentials for personal data.
BEGIN;
CREATE SCHEMA IF NOT EXISTS upex_diagnostics;
REVOKE ALL ON SCHEMA upex_diagnostics FROM PUBLIC;

CREATE TABLE IF NOT EXISTS upex_diagnostics.submissions (
 id UUID PRIMARY KEY,
 created_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
 updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
 origin_page VARCHAR(240) NOT NULL,
 front VARCHAR(20) NOT NULL CHECK (front IN ('main','services','systems','automations','products','partners')),
 locale VARCHAR(5) NOT NULL CHECK (locale IN ('pt-br','en','es')),
 contact_name VARCHAR(80) NOT NULL,
 contact_email VARCHAR(254) NOT NULL,
 contact_phone VARCHAR(30),
 attribution JSONB NOT NULL DEFAULT '{}'::jsonb CHECK (jsonb_typeof(attribution)='object'),
 answers JSONB NOT NULL CHECK (jsonb_typeof(answers)='object'),
 analysis JSONB CHECK (analysis IS NULL OR jsonb_typeof(analysis)='object'),
 pdf_reference TEXT,
 consent_at TIMESTAMPTZ NOT NULL,
 consent_version VARCHAR(40) NOT NULL,
 ai_processing_authorized BOOLEAN NOT NULL DEFAULT FALSE,
 status VARCHAR(20) NOT NULL DEFAULT 'received'
   CHECK (status IN ('received','processing','analyzed','pdf_ready','failed','withdrawn')),
 error_code VARCHAR(80),
 retention_until TIMESTAMPTZ
);
CREATE INDEX IF NOT EXISTS diagnostic_submissions_front_time
 ON upex_diagnostics.submissions(front,created_at DESC);
CREATE INDEX IF NOT EXISTS diagnostic_submissions_retention
 ON upex_diagnostics.submissions(retention_until) WHERE retention_until IS NOT NULL;

-- Events record proven actions, not assumed conversions.
CREATE TABLE IF NOT EXISTS upex_diagnostics.events (
 event_id UUID PRIMARY KEY,
 submission_id UUID NOT NULL REFERENCES upex_diagnostics.submissions(id) ON DELETE CASCADE,
 happened_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
 event_type VARCHAR(40) NOT NULL CHECK (event_type IN (
  'quiz_submitted','analysis_started','analysis_generated','analysis_failed',
  'pdf_generated','pdf_download_requested','pdf_link_opened','email_accepted',
  'email_failed','desk_accepted','desk_failed','appointment_clicked',
  'appointment_confirmed','demo_clicked','demo_started','product_clicked',
  'purchase_confirmed','unsubscribe_requested'
 )),
 channel VARCHAR(20) NOT NULL DEFAULT 'internal',
 metadata JSONB NOT NULL DEFAULT '{}'::jsonb CHECK (jsonb_typeof(metadata)='object')
);
CREATE INDEX IF NOT EXISTS diagnostic_events_submission_time
 ON upex_diagnostics.events(submission_id,happened_at DESC);

-- An independent delivery record for each destination: email and Desk.
CREATE TABLE IF NOT EXISTS upex_diagnostics.outbox (
 id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
 submission_id UUID NOT NULL REFERENCES upex_diagnostics.submissions(id) ON DELETE CASCADE,
 destination VARCHAR(12) NOT NULL CHECK (destination IN ('email','desk')),
 state VARCHAR(20) NOT NULL DEFAULT 'pending'
   CHECK (state IN ('pending','processing','accepted','failed','cancelled')),
 attempts INTEGER NOT NULL DEFAULT 0 CHECK (attempts>=0),
 next_attempt_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
 last_attempt_at TIMESTAMPTZ,
 last_error_code VARCHAR(80),
 provider_message_id TEXT,
 updated_at TIMESTAMPTZ NOT NULL DEFAULT NOW(),
 UNIQUE (submission_id,destination)
);
CREATE INDEX IF NOT EXISTS diagnostic_outbox_pending
 ON upex_diagnostics.outbox(next_attempt_at,id)
 WHERE state IN ('pending','failed');
-- Dedicated least-privilege ingestion role will be provisioned at rollout.
COMMIT;
