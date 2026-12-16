"""Integration test against ephemeral PostgreSQL in GitHub Actions.

No private UpexFlow account credentials or live production data are used.
"""
import json
import os
import pathlib
import sys
import threading
import unittest
import uuid
from http.server import ThreadingHTTPServer
from urllib.error import HTTPError
from urllib.request import Request, urlopen

import psycopg

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from apps.api import main as api


@unittest.skipUnless(os.environ.get("INTELLIGENCE_CI_DB_URL"), "CI database not configured")
class DatabaseIntegrationTests(unittest.TestCase):
    def test_real_postgres_crud_and_tracking_contract(self):
        dsn = os.environ["INTELLIGENCE_CI_DB_URL"]
        api.DSN = dsn
        api.ADMIN_TOKEN = "ci-test-token-only"
        server = ThreadingHTTPServer(("127.0.0.1", 0), api.Handler)
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        base = "http://127.0.0.1:" + str(server.server_address[1])
        slug = "ci-" + uuid.uuid4().hex[:12]
        portfolio_id = product_id = campaign_id = None

        def call(method, path, data=None):
            raw = json.dumps(data).encode() if data is not None else None
            request = Request(base + path, data=raw, method=method,
                              headers={"Authorization":"Bearer ci-test-token-only",
                                       "Content-Type":"application/json"})
            with urlopen(request, timeout=5) as response:
                return response.status, json.load(response)

        try:
            status, portfolio = call("POST", "/api/portfolios",
                                    {"name":"QA Portfolio","slug":slug})
            self.assertEqual(status, 201)
            portfolio_id = portfolio["id"]
            status, product = call("POST","/api/products",
                                   {"portfolio_id":portfolio_id,"name":"QA Product","slug":"qa-product"})
            self.assertEqual(status, 201)
            product_id = product["id"]

            status, campaign = call("POST","/api/campaigns", {
                "product_id": product_id, "name":"QA Campaign", "external_id":"T01",
                "source":"meta", "landing_url":"https://example.com/mapa/",
                "checkout_url":"https://pay.example.com/checkout/",
                "meta_campaign_id":"12345", "hotmart_product_id":"9097865",
                "hotmart_offer_id":"QA1","utm_campaign":"ci-test",
                "events_enabled":["page_view","scroll_depth","cta_click","checkout_click"]
            })
            self.assertEqual(status, 201)
            campaign_id = campaign["id"]

            _, portfolios = call("GET","/api/portfolios")
            self.assertTrue(any(p["slug"] == slug for p in portfolios))
            _, campaigns = call("GET","/api/campaigns")
            self.assertTrue(any(c["id"] == campaign_id for c in campaigns))

            _, contract = call("GET","/api/campaigns/" + str(campaign_id) + "/tracking")
            self.assertEqual(contract["utm_campaign"], "ci-test")
            self.assertEqual(contract["events_enabled"], ["page_view","scroll_depth","cta_click","checkout_click"])
            _, preflight = call("GET","/api/campaigns/" + str(campaign_id) + "/preflight")
            self.assertTrue(preflight["config_complete"])
            self.assertEqual(preflight["external_verification"]["hotmart_webhook"], "not_tested")

            status, edited = call("PATCH", "/api/campaigns/" + str(campaign_id), {
                "utm_campaign":"ci-edited",
                "landing_url":"https://example.com/updated/"
            })
            self.assertEqual(status, 200)
            self.assertEqual(edited["utm_campaign"], "ci-edited")
            _, updated_contract = call("GET","/api/campaigns/" + str(campaign_id) + "/tracking")
            self.assertEqual(updated_contract["utm_campaign"], "ci-edited")

            with self.assertRaises(HTTPError) as bad_patch:
                call("PATCH","/api/campaigns/" + str(campaign_id), {"product_id":999})
            self.assertEqual(bad_patch.exception.code, 400)

            with self.assertRaises(HTTPError) as conflict:
                call("POST","/api/portfolios", {"name":"Duplicate","slug":slug})
            self.assertEqual(conflict.exception.code, 409)
            with self.assertRaises(HTTPError) as bad:
                call("POST","/api/products", {"portfolio_id":999999999999,"name":"Invalid","slug":"invalid"})
            self.assertEqual(bad.exception.code, 400)

            with psycopg.connect(dsn) as db:
                with db.cursor() as cursor:
                    cursor.execute("""INSERT INTO marketing.tracking_events
                        (event_id,campaign_id,session_id,event_type,occurred_at,consent_state)
                        VALUES (%s,%s,%s,%s,now(),%s)""",
                        (uuid.uuid4(),campaign_id,"qa-session","page_view","granted"))
                db.commit()
                with db.cursor() as cursor:
                    cursor.execute("SELECT COUNT(*) FROM marketing.tracking_events WHERE campaign_id=%s",(campaign_id,))
                    self.assertEqual(cursor.fetchone()[0],1)

            # The new Intelligence must calculate native campaign metrics with a real DB.
            _, native = call("GET", "/api/insights/native?days=7&campaign_id=" + str(campaign_id))
            self.assertEqual(native["source"], "native_tracking_events")
            self.assertEqual(len(native["campaigns"]), 1)
            self.assertEqual(native["campaigns"][0]["observed_visits"], 1)
            self.assertEqual(native["campaigns"][0]["event_count"], 1)
            self.assertEqual(native["commercial_purchase_verification"], "not_implemented")

            _, quality = call("GET", "/api/insights/quality")
            self.assertGreaterEqual(quality["registry"]["native_events"],1)
            self.assertEqual(quality["quality_flags"]["legacy_cutover"], "blocked_until_parity")

            _, historical = call("GET", "/api/insights/snapshots?days=3")
            self.assertFalse(historical["live"])
            self.assertEqual(historical["source"], "sanitized_legacy_snapshots")

            # Imported aggregates are privacy-safe, historical, and queryable.
            with psycopg.connect(dsn) as db:
                with db.cursor() as cur:
                    cur.execute("""INSERT INTO marketing.external_daily_aggregates
                        (source_db,campaign_key,event_day,page_view_visits,checkout_visits,events_total)
                        VALUES ('mapa_analytics',%s,CURRENT_DATE,9,2,23)
                        ON CONFLICT DO NOTHING""",(slug,))
                db.commit()
            _, source_daily = call("GET","/api/insights/source-daily?days=7&campaign="+slug)
            self.assertFalse(source_daily["live"])
            self.assertEqual(source_daily["count"],1)
            self.assertEqual(source_daily["items"][0]["page_view_visits"],9)
            self.assertFalse(source_daily["contains_visit_identifiers"])
            _, mined = call("GET","/api/mining/signals?days=3")
            self.assertFalse(mined["live"])
            with psycopg.connect(dsn) as db:
                with db.cursor() as cur:
                    cur.execute("""INSERT INTO diagnostics.aggregate_snapshots(snapshot_key,summary)
                      VALUES ('global','{"submissions":1,"pdf_ready":1,"desk_accepted":1}'::jsonb)
                      ON CONFLICT(snapshot_key) DO NOTHING""")
                db.commit()
            _, diag = call("GET","/api/diagnostics/aggregate")
            self.assertTrue(diag["available"])
            self.assertTrue(diag["legacy_worker_required"])
            self.assertFalse(diag["live"])
            self.assertEqual(diag["summary"]["pdf_ready"],1)
            _, carts = call("GET","/api/integrations/cart-recovery")
            self.assertFalse(carts["automations_duplicated"])

            # Authenticated Hotmart test delivery, replay idempotent, no production n8n.
            import hmac
            import hashlib
            from unittest.mock import patch
            delivery="ci-delivery-" + uuid.uuid4().hex
            payload={"id":delivery,"event":"PURCHASE_APPROVED",
                     "data":{"product":{"id":9097865},"purchase":{"transaction":"ci-txn-"+slug}}}
            digest=hmac.new(b"ci-temporary-hottok",delivery.encode(),hashlib.sha256).hexdigest()
            try:
                with patch.dict(os.environ,{"INTELLIGENCE_HOTMART_HOTTOK":"ci-temporary-hottok"}):
                    request=Request(base+"/webhooks/hotmart",data=json.dumps(payload).encode(),method="POST",
                        headers={"X-HOTMART-HOTTOK":"ci-temporary-hottok","Content-Type":"application/json"})
                    with urlopen(request,timeout=5) as reply:
                        self.assertEqual(reply.status,202)
                        self.assertEqual(json.load(reply)["status"],"recorded")
                    with urlopen(request,timeout=5) as reply:
                        self.assertEqual(reply.status,202)
                        self.assertEqual(json.load(reply)["status"],"duplicate")
                _, hotmart = call("GET","/api/integrations/hotmart?days=7")
                self.assertEqual(hotmart["source"],"verified_hotmart_notifications")
                with psycopg.connect(dsn) as db:
                    with db.cursor() as cur:
                        cur.execute("SELECT COUNT(*) FROM marketing.commerce_notifications WHERE delivery_digest=%s",(digest,))
                        self.assertEqual(cur.fetchone()[0],1)
            finally:
                with psycopg.connect(dsn) as db:
                    with db.cursor() as cur:
                        cur.execute("DELETE FROM marketing.commerce_notifications WHERE delivery_digest=%s",(digest,))
                    db.commit()
        finally:
            with psycopg.connect(dsn) as db:
                with db.cursor() as cursor:
                    cursor.execute("DELETE FROM marketing.external_daily_aggregates WHERE campaign_key=%s",(slug,))
                    cursor.execute("DELETE FROM diagnostics.aggregate_snapshots WHERE snapshot_key='global'")
                    if campaign_id is not None:
                        cursor.execute("DELETE FROM marketing.tracking_events WHERE campaign_id=%s",(campaign_id,))
                        cursor.execute("DELETE FROM marketing.campaigns WHERE id=%s",(campaign_id,))
                    if product_id is not None:
                        cursor.execute("DELETE FROM core.products WHERE id=%s",(product_id,))
                    if portfolio_id is not None:
                        cursor.execute("DELETE FROM core.portfolios WHERE id=%s",(portfolio_id,))
                db.commit()
            server.shutdown()
            server.server_close()


if __name__ == "__main__":
    unittest.main()
