import sys,tempfile,unittest,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"dashboard"))
from product_context import context
class ContextTests(unittest.TestCase):
    def test_isolation_and_aggregate_only(self):
        c="mapa_criterio_t03_202612";s="2026-12-04T19:30:00-03:00"
        a={"scope":"exact_campaign","campaign":c,"since":s,"window_days":7,"complete_aggregates":True,"summary":{"visits":2},"recent_visits":[{"visit_id":"private"}],"visit_events":[{"visit_id":"private"}],
           "conversion_radar":{"schema_version":1,"counts":{"visits":2,"checkout_visits":1,"private":"do-not-share"},
           "by_version":[{"landing_version":"r5.10.1","visits":2,"secret":"do-not-share"}],
           "hotmart":{"matched_notifications":2,"approved_notifications":1,"private":"do-not-share"},
           "hidden_personal":"do-not-share"}}
        with tempfile.TemporaryDirectory() as root:
            d=context(root,"mapa",c,s,7,lambda k:{"available":False},lambda k:(a,100))
            self.assertEqual(d["analytics"]["state"],"stale")
            self.assertNotIn("recent_visits",d["analytics"])
            self.assertNotIn("visit_events",d["analytics"])
            radar=d["analytics"]["conversion_radar"]
            self.assertEqual(radar["counts"]["visits"],2)
            self.assertEqual(radar["hotmart"]["approved_notifications"],1)
            self.assertIsNone(radar["hotmart"]["approved_unique_purchases"])
            self.assertNotIn("do-not-share",json.dumps(radar))
            self.assertNotIn("private",json.dumps(radar))
            self.assertNotIn("visit_id",json.dumps(d["analytics"]))
            self.assertEqual({r["campaign"] for r in d["campaign_history"]},{"mapa_criterio_v2_202612","mapa_criterio_t03_202612","mapa_criterio_t04_202612","mapa_criterio_t05_br_202612","mapa_criterio_t05_latam_202612"})
            with self.assertRaises(ValueError):context(root,"other",c,s,7,lambda k:{},lambda k:(a,0))
