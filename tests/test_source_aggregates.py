import unittest,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from modules.marketing.analytics import source_aggregates

class SourceAggregateTests(unittest.TestCase):
    def test_source_never_claims_live_and_no_raw_ids(self):
        sql=[]
        def db(stmt,params):
            sql.append((stmt,params))
            return [{"source_db":"mapa_analytics","campaign_key":"mapa_t06_br_64comandos",
                     "event_day":"2026-12-15","page_view_visits":10}]
        status,result=source_aggregates.get("/api/insights/source-daily","days=7",db)
        self.assertEqual(status,200)
        self.assertFalse(result["live"])
        self.assertFalse(result["contains_visit_identifiers"])
        self.assertEqual(sql[0][1],(7,"",""))
        self.assertNotIn("visit_id",sql[0][0])

    def test_rejects_sql_injection_filters(self):
        calls=[]
        status,result=source_aggregates.get("/api/insights/source-daily",
            "campaign=ABC%27%3BDROP%20TABLE%20x&days=7",lambda *a:calls.append(a))
        self.assertEqual(status,400)
        self.assertEqual(calls,[])

if __name__=="__main__":unittest.main()
