import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "dashboard"))
from meta_insights import normalize, enrich_details

class R2DetailsTests(unittest.TestCase):
    def baseline(self):
        from datetime import datetime
        from zoneinfo import ZoneInfo
        return normalize({"data":[
            {"ad_id":"120252999997120503","impressions":"60","reach":"50","inline_link_clicks":"2","spend":"2.00"},
            {"ad_id":"120253000388110503","impressions":"40","reach":"30","inline_link_clicks":"1","spend":"1.00"}
        ]},now=datetime(2026,12,5,tzinfo=ZoneInfo("America/Sao_Paulo")),campaign="mapa_criterio_t03_202612")

    def test_deduplicated_reach_and_daily(self):
        result=enrich_details(self.baseline(),{"data":[{"campaign_id":"120252999997100503","impressions":"100","reach":"65"}]},
            {"data":[{"ad_id":"120252999997120503","date_start":"2026-12-04","impressions":"60"},
                      {"ad_id":"120253000388110503","date_start":"2026-12-05","impressions":"40"}]})
        self.assertEqual(result["campaign_reach"],65)
        self.assertEqual(result["daily_impressions"],[{"date":"2026-12-04","impressions":60},{"date":"2026-12-05","impressions":40}])

    def test_no_optional_data_is_not_zero(self):
        result=enrich_details(self.baseline(),None,None)
        self.assertIsNone(result["campaign_reach"])
        self.assertIsNone(result["daily_impressions"])
        self.assertTrue(result["available"])

    def test_mismatch_and_wrong_campaign_rejected(self):
        result=enrich_details(self.baseline(),{"data":[{"campaign_id":"wrong","impressions":"100","reach":"65"}]},
            {"data":[{"ad_id":"120252999997120503","date_start":"2026-12-04","impressions":"99"}]})
        self.assertIsNone(result["campaign_reach"])
        self.assertIsNone(result["daily_impressions"])

    def test_duplicate_rows_rejected(self):
        row={"ad_id":"120252999997120503","date_start":"2026-12-04","impressions":"50"}
        result=enrich_details(self.baseline(),None,{"data":[row,row]})
        self.assertIsNone(result["daily_impressions"])
