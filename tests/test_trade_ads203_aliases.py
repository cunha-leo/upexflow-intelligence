import unittest,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'dashboard'))
from campaign_catalog import aliases_for
product={'product_key':'trade-em-numeros','host':'trade.pressopen.digital','path':'/'}
class AliasesForTrade(unittest.TestCase):
 def test_trade_ads203_link_is_recognized(self):
  ad={'creative':{'object_story_spec':{'link_data':{'link':'https://trade.pressopen.digital/?utm_source=facebook&utm_campaign=ads203&utm_content=c01'}}}}
  self.assertEqual(aliases_for(ad,'120252934827760548',product),['ads203'])
 def test_foreign_domain_is_excluded(self):
  ad={'creative':{'object_story_spec':{'link_data':{'link':'https://example.invalid/?utm_campaign=ads203'}}}}
  self.assertEqual(aliases_for(ad,'120252934827760548',product),[])
 def test_mapa_scope_unchanged(self):
  ad={'creative':{'object_story_spec':{'link_data':{'link':'https://trade.pressopen.digital/?utm_campaign=ads203'}},'url_tags':'utm_campaign=ads202'}}
  self.assertEqual(aliases_for(ad,'120252934827760548',{'product_key':'mapa','host':'upexflow.com','path':'/mapa/'}),['ads202'])
 def test_legacy_utm_tags_still_accepted(self):
  ad={'creative':{'url_tags':'utm_campaign=ads202'}}
  self.assertEqual(aliases_for(ad,'123',product),['ads202'])
if __name__=='__main__':unittest.main()
