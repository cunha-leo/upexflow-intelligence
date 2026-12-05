import sys,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"dashboard"))
from product_context import context
class ContextTests(unittest.TestCase):
    def test_isolation_and_aggregate_only(self):
        c="mapa_criterio_t03_202612";s="2026-12-04T19:30:00-03:00"
        a={"scope":"exact_campaign","campaign":c,"since":s,"window_days":7,"complete_aggregates":True,"summary":{"visits":2},"recent_visits":[{"visit_id":"private"}],"visit_events":[{"visit_id":"private"}]}
        with tempfile.TemporaryDirectory() as root:
            d=context(root,"mapa",c,s,7,lambda k:{"available":False},lambda k:(a,100))
            self.assertEqual(d["analytics"]["state"],"stale")
            self.assertNotIn("recent_visits",d["analytics"])
            self.assertNotIn("visit_events",d["analytics"])
            self.assertEqual(len(d["campaign_history"]),2)
            with self.assertRaises(ValueError):context(root,"other",c,s,7,lambda k:{},lambda k:(a,0))
