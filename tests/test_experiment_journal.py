import sys,tempfile,unittest
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"dashboard"))
from experiment_journal import append,read
class JournalTests(unittest.TestCase):
    def test_persistence_scope_and_correction(self):
        with tempfile.TemporaryDirectory() as root:
            entry={"product_key":"mapa","campaign":"mapa_criterio_t03_202612","category":"landing","occurred_at":"2026-12-05T12:00:00-03:00","title":"Fixture","after":"Versão nova"}
            a=append(root,entry)
            self.assertEqual(read(root)["total"],1)
            self.assertEqual(read(root,"mapa_criterio_v2_202612")["total"],0)
            b=append(root,{**entry,"category":"correction","related_id":a["id"],"after":"Correção"})
            self.assertNotEqual(a["id"],b["id"])
            self.assertEqual(read(root)["total"],2)
    def test_invalid_product_and_timezone(self):
        with tempfile.TemporaryDirectory() as root:
            e={"product_key":"other","category":"landing","occurred_at":"2026-12-05T12:00:00","title":"Fixture","after":"Change"}
            with self.assertRaises(ValueError):append(root,e)
            with self.assertRaises(ValueError):append(root,{**e,"product_key":"mapa"})
