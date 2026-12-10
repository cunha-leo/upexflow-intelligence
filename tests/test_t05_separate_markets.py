"""T05 Brasil x LATAM: segmentação de dados, produto, anúncios e códigos de atribuição."""
import sys,unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"dashboard"))
import campaign_scope
from meta_insights import CAMPAIGNS,normalize
BR="mapa_criterio_t05_br_202612"
ES="mapa_criterio_t05_latam_202612"
BR_ADS={"120253103353010503","120253103343250503"}
ES_ADS={"120253103368230503","120253103375560503"}
class SeparateT05MarketsTests(unittest.TestCase):
 def test_campaigns_are_separate_and_exact(self):
  self.assertEqual(CAMPAIGNS[BR][0],"120253102636340503")
  self.assertEqual(CAMPAIGNS[ES][0],"120253102958080503")
  self.assertEqual(set(CAMPAIGNS[BR][1]),BR_ADS)
  self.assertEqual(set(CAMPAIGNS[ES][1]),ES_ADS)
  self.assertEqual(set(campaign_scope.CAMPAIGN_ADS[BR]),BR_ADS)
  self.assertEqual(set(campaign_scope.CAMPAIGN_ADS[ES]),ES_ADS)
  self.assertFalse(BR_ADS & ES_ADS)
 def test_meta_cannot_leak_other_market_ads(self):
  entries=[{"ad_id":next(iter(BR_ADS)),"impressions":"11","inline_link_clicks":"2","spend":"1.50","actions":[{"action_type":"landing_page_view","value":"1"}]},{"ad_id":next(iter(ES_ADS)),"impressions":"27","inline_link_clicks":"3","spend":"3.00","actions":[{"action_type":"landing_page_view","value":"2"}]}]
  br=normalize({"data":entries},campaign=BR)
  es=normalize({"data":entries},campaign=ES)
  self.assertEqual(br["summary"]["impressions"],11)
  self.assertEqual(es["summary"]["impressions"],27)
  self.assertEqual(br["summary"]["landing_page_views"],1)
  self.assertEqual(es["summary"]["landing_page_views"],2)
  self.assertEqual({x["ad_id"] for x in br["rows"]},BR_ADS)
  self.assertEqual({x["ad_id"] for x in es["rows"]},ES_ADS)
 def test_hotmart_product_and_xcod_are_market_specific(self):
  since="2026-12-10T17:40:00-03:00"
  with patch("campaign_scope._query_campaign",return_value={"ok":True}) as q:
   campaign_scope.query_campaign(BR,since,3)
   args=q.call_args.args
   self.assertEqual(args[4],9097865)
   self.assertEqual(set(args[3]),{"ma"+i for i in BR_ADS})
   campaign_scope.query_campaign(ES,since,3)
   args=q.call_args.args
   self.assertEqual(args[4],9205660)
   self.assertEqual(set(args[3]),{"ml"+i for i in ES_ADS})
 def test_unknown_campaign_fails_closed(self):
  with self.assertRaises(ValueError):campaign_scope.query_campaign("mapa_criterio_t05_draft", "2026-12-10T17:40:00-03:00",3)
if __name__=="__main__":unittest.main()
