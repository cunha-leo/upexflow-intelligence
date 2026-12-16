import unittest,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from modules.diagnostics.aggregate import get

class DiagnosticsAggregateTests(unittest.TestCase):
    def test_empty_state_does_not_claim_success(self):
        status,doc=get("/api/diagnostics/aggregate","",lambda *args:[])
        self.assertEqual(status,200)
        self.assertFalse(doc["available"])
        self.assertTrue(doc["legacy_worker_required"])

    def test_aggregates_never_copy_identity(self):
        status,doc=get("/api/diagnostics/aggregate","",lambda *args:[
            {"summary":{"submissions":1,"pdf_ready":1,"desk_accepted":1},"generated_at":None}])
        self.assertEqual(status,200)
        self.assertEqual(doc["summary"]["submissions"],1)
        self.assertNotIn("email",str(doc))
        self.assertFalse(doc["live"])

if __name__=="__main__":unittest.main()
