"""HTTP security contracts for the operations and historical migration routes."""
import importlib.util
import json
import sys
import threading
import unittest
from pathlib import Path
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.request import Request, urlopen
from http.server import ThreadingHTTPServer

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from apps.api import main as api
from modules.integrations import legacy_read, creative_read


class OperationsHttpTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        api.WEB_DIR=ROOT/"apps/web"
        api.HTML_FILE=api.WEB_DIR/"index.html"
        api.ADMIN_TOKEN="operations-test-token"
        cls.server=ThreadingHTTPServer(("127.0.0.1",0),api.Handler)
        cls.thread=threading.Thread(target=cls.server.serve_forever,daemon=True)
        cls.thread.start()
        cls.url="http://127.0.0.1:"+str(cls.server.server_address[1])

    @classmethod
    def tearDownClass(cls):
        cls.server.shutdown()
        cls.server.server_close()

    def test_history_requires_authentication(self):
        with self.assertRaises(HTTPError) as ctx:
            urlopen(self.url+"/api/operations/history",timeout=3)
        self.assertEqual(ctx.exception.code,401)

    def test_history_returns_only_sanitized_staging_archive(self):
        row={"campaign_key":"mapa_criterio_v2_202612","window_days":7,
             "saved_at":"2026-12-15T00:00:00Z","generated_at":None,
             "summary":{"visits":7,"checkout_click":2},
             "radar":{"checkout_visits":2}}
        with patch.object(api,"sql",return_value=[row]):
            req=Request(self.url+"/api/operations/history",
                        headers={"Authorization":"Bearer operations-test-token"})
            with urlopen(req,timeout=3) as res:
                result=json.load(res)
        self.assertEqual(res.status,200)
        self.assertFalse(result["live"])
        self.assertEqual(result["items"][0]["summary"]["visits"],7)

    def test_operations_read_bridge_with_masked_source(self):
        doc={"analytics":{"summary":{"visits":12,"secret":"private"}},
             "meta":{"available":False},"landing":{"ok":True},
             "limits":{"hotmart_external_verified":False},"generated_at":None,"errors":[]}
        with patch.object(api,"sql",return_value=[{"portfolios":2,"products":3,
            "campaigns":14,"legacy_active":3,"events":0}]),patch.object(legacy_read,"_fetch",return_value=doc):
            req=Request(self.url+"/api/operations/overview?days=3",
                        headers={"Authorization":"Bearer operations-test-token"})
            with urlopen(req,timeout=3) as res:
                result=json.load(res)
        self.assertEqual(result["registry"]["campaigns"],14)
        self.assertTrue(result["legacy_required"])
        self.assertNotIn("private",str(result))

    def test_creative_endpoint_dispatches_before_generic_legacy_routes(self):
        with patch.object(api,"sql",return_value=[{"campaign_key":"mapa_criterio_t05_br_202612"}]),patch.object(creative_read.legacy_read,"_fetch",return_value={"state":"ready","rows":[{"name":"Creative QA","metrics":{"impressions":12,"private_field":"SECRET"}}]}):
            req=Request(self.url+"/api/operations/creatives?campaign=mapa_criterio_t05_br_202612",
                        headers={"Authorization":"Bearer operations-test-token"})
            with urlopen(req,timeout=3) as response:
                status=response.status
                result=json.load(response)
        self.assertEqual(status,200)
        self.assertTrue(result["legacy_required"])
        self.assertEqual(result["rows"][0]["name"],"Creative QA")
        self.assertNotIn("SECRET",str(result))

    def test_invalid_days_return_400(self):
        req=Request(self.url+"/api/operations/overview?days=abcd",
                    headers={"Authorization":"Bearer operations-test-token"})
        with self.assertRaises(HTTPError) as ctx:
            urlopen(req,timeout=3)
        self.assertEqual(ctx.exception.code,400)


if __name__=="__main__":
    unittest.main()
