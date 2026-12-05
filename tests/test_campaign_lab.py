import sys, tempfile, unittest
from datetime import datetime, timezone
from pathlib import Path
from zoneinfo import ZoneInfo

sys.path.insert(0, str(Path(__file__).resolve().parents[1]/"dashboard"))
from campaign_lab import configuration, safe_targeting, window, read_report, metrics, persist, _config_signature

CID="120252999997100503"
KEY="mapa_criterio_t03_202612"
NOW=datetime(2026,12,5,15,tzinfo=timezone.utc)

class LabTests(unittest.TestCase):
    def test_targeting_is_allowlisted(self):
        t=safe_targeting({"age_min":18,"age_max":45,"device_platforms":["mobile"],
            "custom_audiences":[{"id":"PRIVATE","name":"PRIVATE"}],
            "flexible_spec":[{"interests":[{"name":"Leitura"}],"custom_audiences":[{"id":"PRIVATE","name":"PRIVATE"}]}],
            "geo_locations":{"countries":["BR"],"custom_locations":[{"latitude":1,"longitude":2}]}})
        self.assertEqual(t["age_min"],18)
        self.assertEqual(t["custom_audiences_count"],1)
        self.assertEqual(t["geo_locations"]["custom_locations_count"],1)
        self.assertNotIn("PRIVATE",str(t))
        self.assertNotIn("latitude",str(t))
        self.assertEqual(t["public_targeting_groups"][0]["interests"],["Leitura"])
        a=safe_targeting({"custom_audiences":[{"id":"123"}]})
        b=safe_targeting({"custom_audiences":[{"id":"456"}]})
        self.assertNotEqual(a["targeting_fingerprint"],b["targeting_fingerprint"])
        self.assertNotIn("123",str({k:v for k,v in a.items() if k!="targeting_fingerprint"}))
    def test_wrong_campaign_rejected(self):
        self.assertIsNone(configuration(CID,{"id":CID},{"data":[{"id":"12","campaign_id":"WRONG"}]}))
    def test_unknown_config_is_not_default(self):
        c=configuration(CID,{"id":CID},{"data":[{"id":"12","campaign_id":CID}]})
        self.assertIsNone(c["adsets"][0]["targeting"])
        self.assertNotIn("buying_type",c)
    def test_equal_calendar_windows(self):
        a=window("2026-12-03",1,NOW,ZoneInfo("America/Sao_Paulo"))
        b=window("2026-12-04",1,NOW)
        self.assertTrue(a["complete"]);self.assertTrue(b["complete"])
        self.assertEqual(a["days"],b["days"]);self.assertTrue(a["timezone_verified"])
        self.assertFalse(window("2026-12-04",3,NOW)["complete"])
    def test_pending_does_not_read_api(self):
        def fail(*a,**k):raise AssertionError("No read")
        result=read_report(fail,"fake",CID,window("2026-12-04",7,NOW))
        self.assertEqual(result["state"],"window_pending")
    def test_missing_metric_not_zero(self):
        with self.assertRaises(ValueError):metrics({"impressions":10,"spend":1})
        row=metrics({"impressions":0,"inline_link_clicks":0,"spend":0,"account_currency":"BRL"})
        self.assertIsNone(row["ctr"]);self.assertIsNone(row["reach"]);self.assertEqual(row["currency"],"BRL")
    def test_persistence_and_revisions(self):
        with tempfile.TemporaryDirectory() as root:
            p=window("2026-12-04",1,NOW);r={"state":"ok","rows":[{"impressions":12}]}
            c={"id":CID,"adsets":[{"id":"12","targeting":{"age_min":18}}]}
            h=persist(root,KEY,"2026-12-05T12:00:00+00:00",c,p,r)
            self.assertEqual(h["report_count"],1);self.assertEqual(len(h["revisions"]),1)
            h=persist(root,KEY,"2026-12-05T18:00:00+00:00",c,p,r)
            self.assertEqual(h["report_count"],1);self.assertEqual(len(h["revisions"]),1)
            c["adsets"][0]["targeting"]["age_min"]=25
            h=persist(root,KEY,"2026-12-06T12:00:00+00:00",c,p,r)
            self.assertEqual(h["report_count"],2);self.assertEqual(len(h["revisions"]),2)
            self.assertEqual(h["revisions"][0]["configuration"]["adsets"][0]["targeting"]["age_min"],18)

if __name__=="__main__":unittest.main()
