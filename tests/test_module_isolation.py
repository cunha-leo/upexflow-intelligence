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

if __name__=="__main__":
    unittest.main()
