import unittest,sys
from datetime import datetime,timedelta,timezone
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from modules.mining.signals import derive,get

class MiningTests(unittest.TestCase):
    def test_staleness_and_funnel_anomaly(self):
        now=datetime(2026,12,15,tzinfo=timezone.utc)
        doc=derive([{"campaign_key":"T01","saved_at":now-timedelta(days=3),
                    "summary":{"visits":0,"checkout_click":3}}],now)
        self.assertEqual(doc["count"],2)
        self.assertEqual({x["type"] for x in doc["signals"]},{"stale_snapshot","inconsistent_funnel"})
        self.assertFalse(doc["live"])

    def test_valid_input_produces_no_fabricated_signal(self):
        now=datetime.now(timezone.utc)
        doc=derive([{"campaign_key":"T01","saved_at":now,
                    "summary":{"visits":200,"checkout_click":17}}],now)
        self.assertEqual(doc["signals"],[])
        self.assertEqual(doc["source"],"sanitized_historical_snapshots")

    def test_invalid_window_rejected_before_db(self):
        calls=[]
        code,doc=get("/api/mining/signals","days=365",
                     lambda *a:calls.append(a))
        self.assertEqual(code,400)
        self.assertEqual(calls,[])

if __name__=="__main__":unittest.main()
