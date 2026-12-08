import json,sys,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"dashboard"))
from campaign_catalog import PRODUCTS,seed,merge,discover,resolve_dynamic
from catalog_scope import report
P=PRODUCTS[1]
A=P["account_id"]
NEW="120255555555555555"
AD="120255555555555556"
OLD="120252891242400548"
def campaign(id=NEW,account=A,status="ACTIVE"):
    return dict(id=id,account_id=account,name="Campanha descoberta",effective_status=status,start_time="2026-12-08T00:00:00-0300")
def ad(cid=NEW,aid=AD,account=A,url="https://trade.pressopen.digital/",tags="utm_campaign={{campaign.id}}&ad_id={{ad.id}}"):
    return dict(id=aid,account_id=account,campaign_id=cid,name="Novo criativo",effective_status="ACTIVE",creative={"object_story_spec":{"link_data":{"link":url}},"url_tags":tags})
class Response:
    def __init__(self,value):self.value=value
    def __enter__(self):return self
    def __exit__(self,*args):pass
    def read(self,*args):return json.dumps(self.value).encode()
class CatalogTests(unittest.TestCase):
    def test_discovery_and_history(self):
        r=merge(P,seed(P),[campaign()],[ad()])
        n=next(x for x in r if x["id"]==NEW)
        self.assertEqual(n["product_key"],P["product_key"])
        self.assertEqual(n["aliases"],[NEW])
        self.assertEqual(n["ads"][0]["id"],AD)
        self.assertTrue(any(x["id"]==OLD for x in r))
        r=merge(P,r,[campaign(status="PAUSED")],[ad()])
        self.assertEqual(next(x for x in r if x["id"]==NEW)["status"],"PAUSED")
        r=merge(P,r,[],[])
        self.assertEqual(next(x for x in r if x["id"]==NEW)["catalog_presence"],"not_returned")
    def test_conflicting_destination_not_assigned(self):
        r=merge(P,seed(P),[campaign()],[ad(url="https://upexflow.com/mapa/")])
        self.assertIsNone(next(x for x in r if x["id"]==NEW)["product_key"])
    def test_unknown_destination_not_assigned(self):
        a=ad();a["creative"]={}
        r=merge(P,seed(P),[campaign()],[a])
        self.assertIsNone(next(x for x in r if x["id"]==NEW)["product_key"])
    def test_wrong_account_ignored(self):
        r=merge(P,seed(P),[campaign(account="999999999999")],[ad(account="999999999999")])
        self.assertFalse(any(x["id"]==NEW for x in r))
    def test_live_shape_paging_persistence_and_scope(self):
        requests=[]
        def fetch(req,timeout):
            requests.append(req.full_url)
            self.assertNotIn("access_token",req.full_url)
            if "/campaigns?" in req.full_url:
                if "after=NEXT" in req.full_url:return Response({"data":[campaign()]})
                return Response({"data":[],"paging":{"next":"https://invalid.example/?access_token=DO_NOT_FOLLOW","cursors":{"after":"NEXT"}}})
            return Response({"data":[ad(tags="utm_campaign=refino_natal&ad_id={{ad.id}}")]})
        with tempfile.TemporaryDirectory() as d:
            r=discover(P,d,force=True,fetch=fetch,token="test-token-not-real")
            self.assertEqual(r["status"],"current")
            self.assertEqual(len(requests),3)
            p,n=resolve_dynamic(P["portfolio_id"],A,P["product_key"],NEW,d)
            self.assertEqual(n["aliases"],[NEW,"refino_natal"])
            with self.assertRaises(ValueError):resolve_dynamic(PRODUCTS[0]["portfolio_id"],A,P["product_key"],NEW,d)
            with patch("catalog_scope._query_campaign",return_value={"complete_aggregates":True}) as query,patch("catalog_scope.catalog_report",return_value={"available":True}),patch("catalog_scope.trade_connect",side_effect=RuntimeError):
                out=report(P["portfolio_id"],A,P["product_key"],NEW,3,d)
                self.assertEqual(query.call_args.kwargs["ad_ids"],[AD])
                self.assertEqual(query.call_args.kwargs["aliases"],[NEW,"refino_natal"])
                self.assertEqual(query.call_args.args[3],["tn"+AD])
                self.assertEqual(out["analytics"]["campaign_id"],NEW)
            def failed(*args,**kwargs):raise OSError("offline")
            stale=discover(P,d,force=True,fetch=failed,token="test-token-not-real")
            self.assertEqual(stale["status"],"stale")
            self.assertTrue(any(x["id"]==NEW for x in stale["campaigns"]))
if __name__=="__main__":unittest.main()
