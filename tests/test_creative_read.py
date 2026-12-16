import sys,unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from modules.integrations import creative_read


class CreativeReadTests(unittest.TestCase):
    def test_rejects_campaign_not_in_catalog(self):
        calls=[]
        code,doc=creative_read.get("/api/operations/creatives","campaign=unknown123",lambda *args:calls.append(args) or [])
        self.assertEqual(code,404)
        self.assertEqual(len(calls),1)

    def test_filters_metrics_and_identity(self):
        def db(*args):return [{"campaign_key":"mapa_criterio_t05_br_202612"}]
        with patch.object(creative_read.legacy_read,"_fetch",return_value={
            "state":"ready","rows":[{"ad_id":"123","name":"Criativo de teste",
                "state":"active","metrics":{"impressions":100,"spend":19.9,"secret":"token"},
                "customer_email":"private@example.com","creative_id":"private123"}]
        }):
            code,doc=creative_read.get("/api/operations/creatives","campaign=mapa_criterio_t05_br_202612",db)
        self.assertEqual(code,200)
        self.assertTrue(doc["legacy_required"])
        self.assertEqual(doc["rows"][0]["metrics"]["impressions"],100)
        self.assertNotIn("private@example.com",str(doc))
        self.assertNotIn("private123",str(doc))
        self.assertNotIn("token",str(doc))

    def test_filters_invalid_window_without_network_or_db(self):
        calls=[]
        code,doc=creative_read.get("/api/operations/lab","campaign=mapa_criterio_t05_br_202612&days=1000",lambda *a:calls.append(a))
        self.assertEqual(code,400)
        self.assertEqual(calls,[])

    def test_unavailable_is_not_false_zero(self):
        def db(*args):return [{"campaign_key":"mapa_criterio_t05_br_202612"}]
        with patch.object(creative_read.legacy_read,"_fetch",side_effect=TimeoutError("offline")):
            code,doc=creative_read.get("/api/operations/lab","campaign=mapa_criterio_t05_br_202612",db)
        self.assertEqual(code,200)
        self.assertEqual(doc["state"],"unavailable")

if __name__=="__main__":unittest.main()
