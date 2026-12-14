BEGIN;
CREATE SCHEMA IF NOT EXISTS core;
CREATE SCHEMA IF NOT EXISTS marketing;
CREATE TABLE IF NOT EXISTS core.portfolios(id BIGSERIAL PRIMARY KEY,name TEXT NOT NULL,slug TEXT NOT NULL UNIQUE);
CREATE TABLE IF NOT EXISTS core.products(id BIGSERIAL PRIMARY KEY,portfolio_id BIGINT NOT NULL REFERENCES core.portfolios(id),name TEXT NOT NULL,slug TEXT NOT NULL,UNIQUE(portfolio_id,slug));
CREATE TABLE IF NOT EXISTS marketing.campaigns(id BIGSERIAL PRIMARY KEY,product_id BIGINT NOT NULL REFERENCES core.products(id),name TEXT NOT NULL,external_id TEXT NOT NULL,source TEXT NOT NULL DEFAULT 'meta',medium TEXT NOT NULL DEFAULT 'paid',events_enabled TEXT[] NOT NULL DEFAULT ARRAY['page_view','scroll_depth','cta_click','checkout_click'],UNIQUE(product_id,external_id));
COMMIT;
