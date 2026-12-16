"""Integration security + idempotency with fake Hotmart events."""
import sys,unittest,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from modules.integrations import hotmart

SAMPLE={"id":"delivery-uuid-12345","event":"PURCHASE_APPROVED",
        "data":{"product":{"id":9097865},"purchase":{"transaction":"T-123456"}}}

class HotmartSecurityTests(unittest.TestCase):
    def test_missing_secret_fails_closed(self):
        status,doc,row=hotmart.validate("token",json.dumps(SAMPLE).encode(),secret="")
        self.assertEqual(status,503)
        self.assertIsNone(row)

    def test_wrong_hottok_blocked(self):
        status,doc,row=hotmart.validate("wrong",json.dumps(SAMPLE).encode(),secret="correct-secret")
        self.assertEqual(status,401)
        self.assertIsNone(row)

    def test_redacts_transaction_and_personal_data(self):
        sample=dict(SAMPLE)
        sample["data"]=dict(SAMPLE["data"])
        sample["data"]["buyer"]={"name":"PRIVATE CUSTOMER","email":"private@example.com"}
        status,doc,row=hotmart.validate("correct-secret",json.dumps(sample).encode(),secret="correct-secret")
        self.assertEqual(status,200)
        self.assertEqual(row["event_type"],"PURCHASE_APPROVED")
        self.assertEqual(len(row["transaction_digest"]),64)
        self.assertNotIn("T-123456",str(row))
        self.assertNotIn("PRIVATE CUSTOMER",str(row))

    def test_idempotency_and_no_duplicate_emails(self):
        insert=[]
        def db(statement,params):
            insert.append(params)
            return [{"id":1}] if len(insert)==1 else []
        status,first=hotmart.receive("correct-secret",json.dumps(SAMPLE).encode(),db,secret="correct-secret")
        status2,second=hotmart.receive("correct-secret",json.dumps(SAMPLE).encode(),db,secret="correct-secret")
        self.assertEqual(status,202)
        self.assertEqual(status2,202)
        self.assertEqual(first["status"],"recorded")
        self.assertEqual(second["status"],"duplicate")
        self.assertFalse(first["email_dispatch"])
        self.assertEqual(insert[0],insert[1])

    def test_invalid_purchase_without_transaction_never_persists(self):
        d={"id":"delivery-uuid-12345","event":"PURCHASE_APPROVED",
           "data":{"product":{"id":9097865},"purchase":{}}}
        status,doc,row=hotmart.validate("correct-secret",json.dumps(d).encode(),secret="correct-secret")
        self.assertEqual(status,422)
        self.assertIsNone(row)

if __name__=="__main__":unittest.main()
