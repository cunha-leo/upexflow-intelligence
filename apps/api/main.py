"""UpexFlow Intelligence HTTP adapter. Business logic lives in isolated modules."""
import hmac
import json
import os
from pathlib import Path
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse

import psycopg
from psycopg.rows import dict_row
from modules.core.api import get as core_get, post as core_post
from modules.marketing.api import get as marketing_get, post as marketing_post, patch as marketing_patch
from modules.marketing.insights import get as insights_get
from modules.integrations.legacy_read import get as legacy_read_get
from modules.integrations.meta_read import get as meta_read_get
from modules.integrations.hotmart import receive as hotmart_receive, HEADER as HOTMART_HEADER, summary as hotmart_summary
from modules.integrations.creative_read import get as creative_read_get
from modules.cart_recovery.adapter import read_status as cart_read_status
from modules.mining.signals import get as mining_get
from modules.marketing.analytics.source_aggregates import get as source_daily_get
from modules.diagnostics.aggregate import get as diagnostic_aggregate_get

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
            return self.send(200, HTML_FILE.read_bytes(), "text/html; charset=utf-8")
        if path == "/styles.css":
            return self.send(200, (WEB_DIR / "styles.css").read_bytes(), "text/css; charset=utf-8")
        if path == "/app.js":
            return self.send(200, (WEB_DIR / "app.js").read_bytes(), "text/javascript; charset=utf-8")
        if path == "/health":
            try:
                sql("SELECT 1")
                return self.send(200, {"status":"ok","database":"ok"})
            except Exception:
                return self.send(503, {"status":"unavailable"})
        if not path.startswith("/api/"):
            return self.send(404, {"error":"not_found"})
        if not self.authenticated():
            return self.send(401, {"error":"unauthorized"})
        try:
            if path == "/api/operations/history":
                rows=sql("""SELECT campaign_key,window_days,saved_at,generated_at,summary,radar
                            FROM marketing.legacy_scope_snapshots
                            ORDER BY saved_at DESC NULLS LAST LIMIT 25""")
                return self.send(200,{"source":"sanitized_legacy_snapshots",
                                      "live":False,"contains_personal_events":False,
                                      "items":rows})
            if path in ('/api/operations/creatives','/api/operations/experiments','/api/operations/lab'):
                result=creative_read_get(path,urlparse(self.path).query,sql)
                return self.send(*result) if result is not None else self.send(404,{'error':'not_found'})
            if path.startswith("/api/operations/"):
                result=legacy_read_get(path, urlparse(self.path).query, sql)
                return self.send(*result) if result is not None else self.send(404, {"error":"not_found"})
            if path == '/api/diagnostics/aggregate':
                result=diagnostic_aggregate_get(path,urlparse(self.path).query,sql)
                return self.send(*result) if result is not None else self.send(404,{'error':'not_found'})
            if path == '/api/insights/source-daily':
                result=source_daily_get(path,urlparse(self.path).query,sql)
                return self.send(*result) if result is not None else self.send(404,{'error':'not_found'})
            if path == '/api/mining/signals':
                result=mining_get(path,urlparse(self.path).query,sql)
                return self.send(*result) if result is not None else self.send(404,{'error':'not_found'})
            if path == '/api/integrations/cart-recovery':
                return self.send(200,cart_read_status())
            if path == '/api/integrations/hotmart':
                from urllib.parse import parse_qs
                values=parse_qs(urlparse(self.path).query)
                try:
                    days=int(values.get('days',['7'])[0])
                except (ValueError,TypeError):
                    return self.send(400,{'error':'invalid_days'})
                if days not in (1,3,7,14,30):return self.send(400,{'error':'invalid_days'})
                return self.send(200,hotmart_summary(sql,days))
            if path == '/api/integrations/meta':
                result=meta_read_get(path,urlparse(self.path).query,sql)
                return self.send(*result) if result is not None else self.send(404,{'error':'not_found'})
            if path.startswith('/api/insights/'):
                result=insights_get(path,urlparse(self.path).query,sql)
                return self.send(*result) if result is not None else self.send(404,{'error':'not_found'})
            for handler in (core_get, marketing_get):
                result = handler(path, sql)
                if result is not None:
                    return self.send(*result)
            return self.send(404, {"error":"not_found"})
        except Exception:
            return self.send(503, {"error":"service_unavailable"})

    def do_PATCH(self):
        if not self.authenticated():
            return self.send(401, {"error":"unauthorized"})
        try:
            length = int(self.headers.get("Content-Length","0"))
            if length < 2 or length > 8192:
                return self.send(413, {"error":"invalid_body_size"})
            data = json.loads(self.rfile.read(length))
            result = marketing_patch(urlparse(self.path).path, data, sql)
            return self.send(*result) if result is not None else self.send(404, {"error":"not_found"})
        except (TypeError, ValueError, KeyError, json.JSONDecodeError):
            return self.send(400, {"error":"invalid_payload"})
        except Exception:
            return self.send(503, {"error":"service_unavailable"})

    def do_POST(self):
        if urlparse(self.path).path == "/webhooks/hotmart":
            try:
                length=int(self.headers.get("Content-Length","0"))
                if length<2 or length>65536:
                    return self.send(413,{"error":"invalid_body_size"})
                code,result=hotmart_receive(
                    self.headers.get(HOTMART_HEADER,""),
                    self.rfile.read(length),sql)
                return self.send(code,result)
            except Exception:
                return self.send(503,{"error":"receiver_unavailable"})
        if not self.authenticated():
            return self.send(401, {"error":"unauthorized"})
        try:
            length = int(self.headers.get("Content-Length", "0"))
            if length < 2 or length > 8192:
                return self.send(413, {"error":"invalid_body_size"})
            data = json.loads(self.rfile.read(length))
            if not isinstance(data,dict):
                return self.send(400, {"error":"invalid_payload"})
            if any(len(str(v))>300 for v in data.values()):
                return self.send(400, {"error":"field_too_long"})
            path = urlparse(self.path).path
            for handler in (core_post, marketing_post):
                result = handler(path, data, sql)
                if result is not None:
                    return self.send(*result)
            return self.send(404, {"error":"not_found"})
        except (TypeError, ValueError, KeyError, json.JSONDecodeError):
            return self.send(400, {"error":"invalid_payload"})
        except psycopg.errors.UniqueViolation:
            return self.send(409, {"error":"already_exists"})
        except psycopg.errors.ForeignKeyViolation:
            return self.send(400, {"error":"unknown_parent"})
        except Exception:
            return self.send(503, {"error":"service_unavailable"})


if __name__ == "__main__":
    ThreadingHTTPServer(("0.0.0.0", int(os.environ.get("PORT", "8000"))), Handler).serve_forever()
