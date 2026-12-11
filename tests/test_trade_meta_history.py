"""Regression: deleting a Meta ad must not zero the campaign's historical totals."""
import json
import os
import sys
import unittest
from pathlib import Path
from unittest.mock import patch
from urllib.parse import urlsplit, parse_qs

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "dashboard"))
from meta_insights import catalog_report, normalize, reconcile_trade_campaign_summary

CAMPAIGN = "120252891242400548"
C01 = "120252891242410548"
C02 = "120252908000000001"

class FakeResponse:
    status = 200

    def __init__(self, payload):
        self.payload = payload

    def __enter__(self):
        return self

    def __exit__(self, *_):
        return False

    def read(self, _):
        return json.dumps(self.payload).encode("utf-8")

class TradeDeletedAdHistoryTests(unittest.TestCase):
    def product(self):
        return {"prefix": "TRADE"}

    def row(self):
        return {"id": CAMPAIGN, "name": "ADS202 | Trade em Números",
                "start": "2026-12-08",
                "ads": [{"id": C01, "name": "C01 original"},
                        {"id": C02, "name": "C02 organização"}]}

    def fake_meta(self, wrong=False):
        def fetch(request, timeout=None):
            q = parse_qs(urlsplit(request.full_url).query)
            if q.get("level") == ["campaign"]:
                return FakeResponse({"data": [{
                    "campaign_id": "999" if wrong else CAMPAIGN,
                    "impressions": "204", "inline_link_clicks": "25",
                    "spend": "9.49", "reach": "190", "actions": []
                }]})
            return FakeResponse({"data": []})
        return fetch

    @patch.dict(os.environ, {"TRADE_META_ACCESS_TOKEN": "x" * 40})
    def test_deleted_ad_is_preserved_in_campaign_total(self):
        result = catalog_report(
            self.product(), self.row(), fetch=self.fake_meta(),
            clock=lambda: 100.0, force=True
        )
        self.assertTrue(result["available"])
        self.assertEqual(result["summary"]["impressions"], 204)
        self.assertEqual(result["summary"]["link_clicks"], 25)
        self.assertEqual(result["summary"]["spend"], 9.49)
        self.assertEqual(result["campaign_reach"], 190)
        self.assertEqual(result["summary"]["landing_page_views"], 0)
        self.assertEqual(result["summary_scope"], "campaign")
        self.assertFalse(result["ad_breakdown_complete"])
        self.assertEqual(len(result["rows"]), 2)
        self.assertTrue(all(a["impressions"] == 0 for a in result["rows"]))

    @patch.dict(os.environ, {"TRADE_META_ACCESS_TOKEN": "x" * 40})
    def test_wrong_campaign_fails_closed_not_zero(self):
        result = catalog_report(
            self.product(), self.row(), fetch=self.fake_meta(wrong=True),
            clock=lambda: 100.0, force=True
        )
        self.assertFalse(result["available"])
        self.assertEqual(result["reason"], "read_failed")

    def test_conflicting_aggregate_rejected(self):
        details = normalize(
            {"data": [{"ad_id": C01, "impressions": "60",
                       "inline_link_clicks": "4", "spend": "5.00"}]},
            campaign="meta_" + CAMPAIGN,
            scope_config=(CAMPAIGN, {C01: "original"}, "2026-12-08", "ADS202")
        )
        with self.assertRaises(ValueError):
            reconcile_trade_campaign_summary(details, {"data": [{
                "campaign_id": CAMPAIGN, "impressions": "50",
                "inline_link_clicks": "2", "spend": "4.00"
            }]})

if __name__ == "__main__":
    unittest.main()
