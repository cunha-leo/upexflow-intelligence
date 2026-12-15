import sys
import unittest
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from modules.core import api as core
from modules.marketing import api as marketing


class ModuleBoundaryTests(unittest.TestCase):
    def test_core_does_not_claim_marketing_routes(self):
        self.assertIsNone(core.get("/api/campaigns", lambda *args: None))
        self.assertIsNone(core.post("/api/campaigns", {}, lambda *args: None))

    def test_marketing_does_not_claim_core_routes(self):
        self.assertIsNone(marketing.get("/api/portfolios", lambda *args: None))
        self.assertIsNone(marketing.post("/api/products", {}, lambda *args: None))

    def test_marketing_rejects_bad_events_without_touching_db(self):
        calls=[]
        def db(*args): calls.append(args)
        status, value = marketing.post("/api/campaigns",{
            "name":"QA Test","product_id":1,"external_id":"T1",
            "events_enabled":["page_view","unsupported_event"]
        },db)
        self.assertEqual(status,400)
        self.assertEqual(value["error"],"invalid_events_enabled")
        self.assertFalse(calls)

    def test_core_rejects_invalid_slug_without_touching_db(self):
        calls=[]
        status, value = core.post("/api/portfolios",
          {"name":"QA Test","slug":"BAD SLUG"},lambda *args:calls.append(args))
        self.assertEqual(status,400)
        self.assertEqual(value["error"],"invalid_slug")
        self.assertFalse(calls)

    def test_marketing_edit_rejects_unsafe_fields_without_db(self):
        calls=[]
        status, value=marketing.patch("/api/campaigns/1",
            {"product_id":99},lambda *args:calls.append(args))
        self.assertEqual(status,400)
        self.assertEqual(value["error"],"invalid_edit_fields")
        self.assertFalse(calls)

    def test_marketing_edit_rejects_insecure_landing_without_db(self):
        calls=[]
        status, value=marketing.patch("/api/campaigns/1",
            {"landing_url":"http://example.com"},lambda *args:calls.append(args))
        self.assertEqual(status,400)
        self.assertEqual(value["error"],"invalid_https_url")
        self.assertFalse(calls)

    def test_marketing_edit_validated_whitelist(self):
        calls=[]
        def fake_db(sql,values):
            calls.append((sql,values))
            return [{"id":1, "name":"Campanha Ajustada"}]
        status, result=marketing.patch("/api/campaigns/1",
            {"name":"  Campanha Ajustada  ","utm_campaign":"novo_teste"},fake_db)
        self.assertEqual(status,200)
        self.assertEqual(result["name"],"Campanha Ajustada")
        self.assertIn("SET name=%s, utm_campaign=%s",calls[0][0])
        self.assertEqual(calls[0][1],("Campanha Ajustada","novo_teste",1))

if __name__=="__main__":
    unittest.main()
