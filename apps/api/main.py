"""UpexFlow Intelligence web+API service; isolated staging foundation."""
import json
import os
import re
import hmac
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs

import psycopg
from psycopg.rows import dict_row
from modules.marketing.contract import safe_https, tracking_contract, preflight, DEFAULT_EVENTS, ALLOWED_EVENTS

DSN = os.environ.get("DATABASE_URL", "")
ADMIN_TOKEN = os.environ.get("INTELLIGENCE_ADMIN_TOKEN", "")
WEB_DIR = Path(__file__).parent / "web"
HTML_FILE = WEB_DIR / "index.html"


def sql(statement, params=()):
    if not DSN:
        raise RuntimeError("database_unconfigured")
    with psycopg.connect(DSN, row_factory=dict_row, connect_timeout=3) as conn:
        with conn.cursor() as cur:
            cur.execute(statement, params)
            return cur.fetchall() if cur.description else []


class Handler(BaseHTTPRequestHandler):
    def send(self, status, payload, mime="application/json; charset=utf-8"):
        body = json.dumps(payload, default=str).encode() if not isinstance(payload, bytes) else payload
        self.send_response(status)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(body)

    def authenticated(self):
        supplied = self.headers.get("Authorization", "")
        return bool(ADMIN_TOKEN) and hmac.compare_digest(supplied, "Bearer " + ADMIN_TOKEN)

    def do_OPTIONS(self):
        self.send(405, {"error": "method_not_allowed"})

    def do_GET(self):
        path = urlparse(self.path).path
        if path in ("/", "/index.html"):
            html = HTML_FILE.read_bytes()
            return self.send(200, html, "text/html; charset=utf-8")
        if path == "/styles.css":
            return self.send(200, (WEB_DIR / "styles.css").read_bytes(), "text/css; charset=utf-8")
        if path == "/app.js":
            return self.send(200, (WEB_DIR / "app.js").read_bytes(), "text/javascript; charset=utf-8")
        if path == "/health":
            try:
                sql("SELECT 1")
                return self.send(200, {"status": "ok", "database": "ok"})
            except Exception:
                return self.send(503, {"status": "unavailable"})
        if not path.startswith("/api/"):
            return self.send(404, {"error": "not_found"})
        if not self.authenticated():
            return self.send(401, {"error": "unauthorized"})
        try:
            if path == "/api/portfolios":
                return self.send(200, sql("SELECT id,name,slug FROM core.portfolios ORDER BY id"))
            if path == "/api/products":
                return self.send(200, sql("SELECT id,portfolio_id,name,slug FROM core.products ORDER BY id"))
            if path == "/api/campaigns":
                return self.send(200, sql("SELECT id,product_id,name,external_id,source,medium,landing_url,checkout_url,meta_campaign_id,hotmart_product_id,hotmart_offer_id,utm_campaign,status,events_enabled FROM marketing.campaigns ORDER BY id DESC"))
            m = re.fullmatch(r"/api/campaigns/([1-9][0-9]*)/(tracking|preflight)", path)
            if m:
                rows = sql("""SELECT c.id,c.external_id,c.source,c.medium,c.events_enabled,c.landing_url,c.checkout_url,c.meta_campaign_id,c.hotmart_product_id,c.hotmart_offer_id,c.utm_campaign,
                         p.slug AS product,f.slug AS portfolio FROM marketing.campaigns c
                         JOIN core.products p ON p.id=c.product_id
                         JOIN core.portfolios f ON f.id=p.portfolio_id
                         WHERE c.id=%s""", (int(m.group(1)),))
                if not rows:
                    return self.send(404, {"error": "campaign_not_found"})
                row = rows[0]
                if m.group(2) == "preflight":
                    return self.send(200, preflight(row))
                return self.send(200, tracking_contract(row))
            return self.send(404, {"error": "not_found"})
        except Exception:
            return self.send(503, {"error": "service_unavailable"})

    def do_POST(self):
        path = urlparse(self.path).path
        if not self.authenticated():
            return self.send(401, {"error": "unauthorized"})
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if length < 2 or length > 8192:
                return self.send(413, {"error": "invalid_body_size"})
            data = json.loads(self.rfile.read(length))
            if not isinstance(data, dict):
                return self.send(400, {"error": "invalid_payload"})
            if any(len(str(value)) > 300 for value in data.values()):
                return self.send(400, {"error": "field_too_long"})
            name = data.get("name")
            if not isinstance(name, str) or not 2 <= len(name.strip()) <= 150:
                return self.send(400, {"error": "invalid_name"})
            if path == "/api/portfolios":
                slug = data.get("slug", "")
                if not isinstance(slug, str) or not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,79}", slug):
                    return self.send(400, {"error": "invalid_slug"})
                rows = sql("INSERT INTO core.portfolios(name,slug) VALUES (%s,%s) RETURNING id,name,slug", (name.strip(),slug))
            elif path == "/api/products":
                slug = data.get("slug", "")
                if not isinstance(slug, str) or not re.fullmatch(r"[a-z0-9][a-z0-9-]{0,79}", slug):
                    return self.send(400, {"error": "invalid_slug"})
                rows = sql("INSERT INTO core.products(portfolio_id,name,slug) VALUES (%s,%s,%s) RETURNING id,name,slug", (int(data["portfolio_id"]),name.strip(),slug))
            elif path == "/api/campaigns":
                external_id = str(data.get("external_id","")).strip()
                source = str(data.get("source","meta")).strip()
                if not 1 <= len(external_id) <= 100 or source not in ("meta","google","organic"):
                    return self.send(400, {"error": "invalid_campaign"})
                landing = data.get("landing_url","")
                checkout = data.get("checkout_url","")
                if not isinstance(landing,str) or not isinstance(checkout,str) or not safe_https(landing) or not safe_https(checkout):
                    return self.send(400, {"error": "invalid_https_url"})
                meta_id = str(data.get("meta_campaign_id","")).strip()
                hotmart_id = str(data.get("hotmart_product_id","")).strip()
                offer_id = str(data.get("hotmart_offer_id","")).strip()
                utm = str(data.get("utm_campaign","")).strip()
                events = data.get("events_enabled", DEFAULT_EVENTS)
                if not isinstance(events, list) or not events or len(events)>5 or any(not isinstance(e,str) or e not in ALLOWED_EVENTS for e in events) or len(set(events)) != len(events):
                    return self.send(400, {"error": "invalid_events_enabled"})
                if any(len(v)>100 for v in (meta_id,hotmart_id,offer_id,utm)):
                    return self.send(400, {"error": "identifier_too_long"})
                rows = sql("""INSERT INTO marketing.campaigns(product_id,name,external_id,source,medium,
                             landing_url,checkout_url,meta_campaign_id,hotmart_product_id,hotmart_offer_id,utm_campaign,events_enabled)
                           VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s) RETURNING id,name,external_id""",
                           (int(data["product_id"]),name.strip(),external_id,source,"organic" if source=="organic" else "paid",
                            landing,checkout,meta_id,hotmart_id,offer_id,utm,events))
            else:
                return self.send(404, {"error": "not_found"})
            return self.send(201, rows[0])
        except (TypeError,ValueError,KeyError,json.JSONDecodeError):
            return self.send(400, {"error": "invalid_payload"})
        except psycopg.errors.UniqueViolation:
            return self.send(409, {"error": "already_exists"})
        except psycopg.errors.ForeignKeyViolation:
            return self.send(400, {"error": "unknown_parent"})
        except Exception:
            return self.send(503, {"error": "service_unavailable"})


if __name__ == "__main__":
    ThreadingHTTPServer(("0.0.0.0", int(os.environ.get("PORT", "8000"))), Handler).serve_forever()