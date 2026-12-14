import unittest
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from modules.marketing.contract import safe_https, preflight, tracking_contract

class MarketingContractsTests(unittest.TestCase):
    def test_https_only(self):
        self.assertTrue(safe_https("https://upexflow.com/mapa/"))
        self.assertFalse(safe_https("http://upexflow.com/mapa/"))
        self.assertFalse(safe_https("javascript:alert(1)"))
        self.assertFalse(safe_https("https://user:password@host.com/"))

    def test_preflight_does_not_claim_external_validation(self):
        row = {"id": 7,"source":"meta","landing_url":"https://example.com",
            "checkout_url":"https://checkout.example.com","meta_campaign_id":"123",
            "hotmart_product_id":"456","events_enabled":["page_view"]}
        result = preflight(row)
        self.assertTrue(result["config_complete"])
        self.assertTrue(all(v == "not_tested" for v in result["external_verification"].values()))

    def test_tracking_contract(self):
        row={"id":1,"portfolio":"upexflow","product":"mapa","source":"meta",
             "medium":"paid","external_id":"T01","utm_campaign":"","events_enabled":["page_view"],
             "meta_campaign_id":"123","hotmart_product_id":"9097865"}
        cfg=tracking_contract(row)
        self.assertEqual(cfg["utm_campaign"],"T01")
        self.assertEqual(cfg["portfolio"],"upexflow")
        self.assertTrue(cfg["configured_sources"]["meta_campaign"])

if __name__ == "__main__":
    unittest.main()
