import sys
import unittest
from datetime import datetime,timezone,timedelta
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from modules.marketing import insights

class NativeAnalyticsTests(unittest.TestCase):
    def test_rejects_bad_filter_without_db(self):
        calls=[]
        for query in ("days=0","days=999","days=7&campaign_id=abc","days=1&campaign_id=-3"):
            with self.subTest(query=query):
                self.assertEqual(insights.get("/api/insights/native",query,lambda *a:calls.append(a))[0],400)
        self.assertEqual(calls,[])

    def test_native_metrics_are_not_sales(self):
        statements=[]
        def db(statement,params=()):
            statements.append((statement,params))
            return [{"campaign_id":1,"observed_visits":4,"checkout_visits":2,"event_count":12}]
        code,data=insights.get("/api/insights/native","days=7&campaign_id=1",db)
        self.assertEqual(code,200)
        self.assertEqual(data["source"],"native_tracking_events")
        self.assertEqual(data["commercial_purchase_verification"],"not_implemented")
        self.assertEqual(statements[0][1],(7,1,1))
        self.assertIn("COUNT(DISTINCT e.session_id)",statements[0][0])

    def test_snapshot_is_historical_and_age_labeled(self):
        def db(*args):
            return [{"campaign_key":"T01","window_days":3,
                     "saved_at":datetime.now(timezone.utc)-timedelta(hours=3),
                     "summary":{"visits":5},"generated_at":None,
                     "by_day":[],"radar":{}}]
        code,doc=insights.get("/api/insights/snapshots","days=3",db)
        self.assertEqual(code,200)
        self.assertFalse(doc["live"])
        self.assertEqual(doc["items"][0]["summary"]["visits"],5)
        self.assertTrue(doc["items"][0]["snapshot_only"])
        self.assertTrue(2<=doc["items"][0]["age_hours"]<=4)

    def test_quality_never_claims_external_integrations(self):
        code,doc=insights.get("/api/insights/quality","",lambda *a:[{"portfolios":2}])
        self.assertEqual(code,200)
        self.assertEqual(doc["quality_flags"]["hotmart_unique_purchases"],"not_verified")
        self.assertEqual(doc["quality_flags"]["legacy_cutover"],"blocked_until_parity")
        self.assertEqual(doc["registry"]["portfolios"],2)

if __name__=="__main__":
    unittest.main()
