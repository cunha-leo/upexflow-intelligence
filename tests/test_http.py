import importlib.util
import json
import pathlib
import sys
import threading
import unittest
from http.server import ThreadingHTTPServer
from urllib.error import HTTPError
from urllib.request import Request, urlopen

ROOT = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
spec = importlib.util.spec_from_file_location("intelligence_api_test", ROOT / "apps/api/main.py")
api = importlib.util.module_from_spec(spec)
spec.loader.exec_module(api)

class HttpContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        api.WEB_DIR = ROOT / "apps/web"
        api.HTML_FILE = api.WEB_DIR / "index.html"
        api.ADMIN_TOKEN = "test-only-token"
        cls.server = ThreadingHTTPServer(("127.0.0.1", 0), api.Handler)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.url = "http://127.0.0.1:" + str(cls.server.server_address[1])

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()

    def test_dashboard_responds_without_database(self):
        with urlopen(self.url + "/", timeout=3) as res:
            self.assertEqual(res.status, 200)
            self.assertIn(b"UpexFlow Intelligence", res.read())

    def test_static_assets(self):
        for path, marker in [("/app.js", b"function render"), ("/styles.css", b".shell")]:
            with self.subTest(path=path):
                with urlopen(self.url + path, timeout=3) as response:
                    self.assertEqual(response.status, 200)
                    self.assertIn(marker, response.read())

    def test_unauthenticated_api_is_blocked(self):
        with self.assertRaises(HTTPError) as ctx:
            urlopen(self.url + "/api/portfolios", timeout=3)
        self.assertEqual(ctx.exception.code, 401)

    def test_unauthenticated_write_is_blocked(self):
        request = Request(self.url + "/api/portfolios", data=b'{"name":"Test","slug":"test"}', method="POST")
        with self.assertRaises(HTTPError) as ctx:
            urlopen(request, timeout=3)
        self.assertEqual(ctx.exception.code, 401)

    def test_invalid_payload_rejected_before_db(self):
        request = Request(self.url + "/api/portfolios", data=b'{"name":"A","slug":"A INVALID"}',
            headers={"Authorization":"Bearer test-only-token"}, method="POST")
        with self.assertRaises(HTTPError) as ctx:
            urlopen(request, timeout=3)
        self.assertEqual(ctx.exception.code, 400)

    def test_config_preflight_endpoint(self):
        previous = api.sql
        api.sql = lambda statement, params=(): [{
            "id": 9, "portfolio": "upexflow", "product": "mapa",
            "source": "meta", "medium": "paid", "external_id": "T09",
            "utm_campaign": "T09", "landing_url": "https://example.com",
            "checkout_url": "https://checkout.example.com",
            "meta_campaign_id": "123", "hotmart_product_id": "456",
            "hotmart_offer_id": "H1", "events_enabled": ["page_view"]
        }]
        try:
            request = Request(self.url + "/api/campaigns/9/preflight",
                headers={"Authorization": "Bearer test-only-token"})
            with urlopen(request, timeout=3) as res:
                payload = json.load(res)
                self.assertTrue(payload["config_complete"])
                self.assertEqual(payload["external_verification"]["hotmart_webhook"], "not_tested")
        finally:
            api.sql = previous

    def test_http_landing_rejected(self):
        payload = json.dumps({"name":"Campaign","product_id":1,"external_id":"T01",
             "landing_url":"http://insecure.example"}).encode()
        request = Request(self.url + "/api/campaigns",data=payload,
            headers={"Authorization":"Bearer test-only-token"},method="POST")
        with self.assertRaises(HTTPError) as ctx:
            urlopen(request,timeout=3)
        self.assertEqual(ctx.exception.code,400)
    def test_health_indicates_missing_db(self):
        with self.assertRaises(HTTPError) as ctx:
            urlopen(self.url + "/health", timeout=3)
        self.assertEqual(ctx.exception.code, 503)

if __name__ == "__main__":
    unittest.main()
