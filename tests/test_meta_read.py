"""Deterministic Meta API normalization tests; no live calls."""
import sys,unittest,json
from pathlib import Path
from datetime import datetime
from zoneinfo import ZoneInfo
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from modules.integrations import meta_read


class Response:
    def __init__(self,payload):
        self.payload=json.dumps(payload).encode()
    def __enter__(self):return self
    def __exit__(self,*args):return False
    def read(self,n):return self.payload


class MetaReadTests(unittest.TestCase):
    def test_partial_response_is_not_misreported_as_complete(self):
        with self.assertRaisesRegex(ValueError,"partial_meta_report"):
            meta_read.normalize({"data":[],"paging":{"next":"https://unexpected"}},"123",7,datetime.now(meta_read.BRT))

    def test_aggregate_does_not_double_count_campaign_reach(self):
        now=datetime(2026,12,16,tzinfo=ZoneInfo("America/Sao_Paulo"))
        doc=meta_read.normalize({"data":[
            {"ad_id":"123456","campaign_id":"999","impressions":"1000",
             "inline_link_clicks":"10","spend":"20.50","actions":[{"action_type":"landing_page_view","value":"8"}]},
            {"ad_id":"123457","campaign_id":"999","impressions":"500",
             "inline_link_clicks":"5","spend":"10.00","actions":[{"action_type":"landing_page_view","value":"4"}]}
        ]},"999",7,now)
        self.assertEqual(doc["summary"]["impressions"],1500)
        self.assertEqual(doc["summary"]["link_clicks"],15)
        self.assertEqual(doc["summary"]["spend"],30.5)
        self.assertEqual(doc["summary"]["landing_page_views"],12)
        self.assertIsNone(doc["campaign_unique_reach"])

    def test_not_configured_requires_no_request(self):
        calls=[]
        with patch.object(meta_read,"_token",return_value=""):
            code,doc=meta_read.get("/api/integrations/meta","campaign_id=2",lambda *a:[{"meta_campaign_id":"999"}],fetch=lambda *a,**k:calls.append(a))
        self.assertEqual(code,200)
        self.assertFalse(doc["available"])
        self.assertEqual(calls,[])

    def test_native_query_uses_bearer_header_and_fixed_graph_host(self):
        captured={}
        def fetch(req,timeout):
            captured["url"]=req.full_url
            captured["auth"]=req.headers.get("Authorization")
            captured["timeout"]=timeout
            return Response({"data":[]})
        with patch.object(meta_read,"_token",return_value="secret-in-test"):
            code,doc=meta_read.get("/api/integrations/meta","campaign_id=7&days=7",
                lambda *a:[{"meta_campaign_id":"123456"}],fetch=fetch,
                now=datetime(2026,12,16,tzinfo=meta_read.BRT))
        self.assertEqual(code,200)
        self.assertTrue(doc["available"])
        self.assertTrue(captured["url"].startswith("https://graph.facebook.com/v27.0/123456/insights?"))
        self.assertNotIn("secret-in-test",captured["url"])
        self.assertEqual(captured["auth"],"Bearer secret-in-test")

if __name__=="__main__": unittest.main()
