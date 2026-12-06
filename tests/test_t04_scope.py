import sys, unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"dashboard"))
from campaign_scope import CAMPAIGN_ADS
from meta_insights import CAMPAIGNS, normalize
class T04ScopeTests(unittest.TestCase):
    def test_exact_ids(self):
        key="mapa_criterio_t04_202612"
        cid,ads,_,_=CAMPAIGNS[key]
        self.assertEqual(cid,"120253025750210503")
        self.assertEqual(set(ads),set(CAMPAIGN_ADS[key]))
        self.assertEqual(set(ads),{"120253025799700503","120253025774020503"})
        self.assertFalse(set(ads)&{x for k,ids in CAMPAIGN_ADS.items() if k!=key for x in ids})
        result=normalize({"data":[{"ad_id":"120252999997120503","impressions":"999"}]},campaign=key)
        self.assertEqual(result["summary"]["impressions"],0)
        self.assertEqual({r["ad_id"] for r in result["rows"]},set(ads))
    def test_lpv_is_reported_not_guessed(self):
        key="mapa_criterio_t04_202612"
        result=normalize({"data":[{"ad_id":"120253025799700503","impressions":"10","actions":[{"action_type":"landing_page_view","value":"3"}]}]},campaign=key)
        self.assertEqual(result["summary"]["landing_page_views"],3)
        missing=normalize({"data":[{"ad_id":"120253025799700503","impressions":"10"}]},campaign=key)
        self.assertIsNone(missing["summary"]["landing_page_views"])
