import sys,unittest,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from modules.cart_recovery import adapter

class Response:
    def __init__(self,value):self.raw=json.dumps(value).encode()
    def __enter__(self):return self
    def __exit__(self,*args):return False
    def read(self,n):return self.raw

class CartRecoveryReadTests(unittest.TestCase):
    def test_without_key_no_external_requests(self):
        requested=[]
        doc=adapter.read_status(fetch=lambda *a,**k:requested.append(a),api_key="")
        self.assertFalse(doc["available"])
        self.assertIsNone(doc["live_active"])
        self.assertFalse(doc["automations_duplicated"])
        self.assertEqual(requested,[])

    def test_signed_read_only_api_has_no_write_action(self):
        seen=[]
        def fetch(req,timeout):
            seen.append((req.get_method(),req.full_url,req.headers.get("X-n8n-api-key")))
            if "/workflows/" in req.full_url:
                return Response({"id":adapter.WORKFLOW_ID,"active":True,"updatedAt":"2026-12-15T00:00:00Z"})
            return Response({"data":[{"id":"100","workflowId":adapter.WORKFLOW_ID,
                                      "status":"success","startedAt":"2026-12-15T00:00:00Z"}]})
        result=adapter.read_status(fetch=fetch,api_key="test-secret-not-real")
        self.assertTrue(result["available"])
        self.assertTrue(result["live_active"])
        self.assertEqual(result["last_execution"]["status"],"success")
        self.assertTrue(all(method=="GET" for method,_,_ in seen))
        self.assertTrue(all(url.startswith(adapter.N8N_BASE_URL+"/api/v1/") for _,url,_ in seen))
        self.assertNotIn("test-secret-not-real",str(result))

    def test_wrong_workflow_id_rejected(self):
        def fetch(req,timeout):
            return Response({"id":"unknown","active":True})
        result=adapter.read_status(fetch=fetch,api_key="test")
        self.assertFalse(result["available"])
        self.assertIsNone(result["live_active"])

if __name__=="__main__":unittest.main()
