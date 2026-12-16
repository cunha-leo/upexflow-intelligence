"""Export contract prevents visit-level data from entering new Postgres."""
import importlib.util
import json
import tempfile
import unittest
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location("aggregate_export",ROOT/"tools/export_legacy_aggregates.py")
exporter=importlib.util.module_from_spec(spec)
spec.loader.exec_module(exporter)


class SanitizedSnapshotTests(unittest.TestCase):
    def test_export_omits_private_events_and_only_keeps_numeric_aggregates(self):
        with tempfile.TemporaryDirectory() as tmp:
            source={
                "key":{"campaign":"mapa_criterio_t03_202612","since":"2026-12-04T00:00:00-03:00","days":3},
                "saved_at":"2026-12-15T00:00:00Z",
                "result":{"scope":"exact_campaign","complete_aggregates":True,
                    "campaign":"mapa_criterio_t03_202612",
                    "generated_at":"2026-12-15T00:00:00Z",
                    "summary":{"visits":9,"checkout_click":2,"private_email":"secret@example.com"},
                    "recent_visits":[{"email":"secret@example.com","visit_id":"private"}],
                    "visit_events":[{"visit_id":"private"}],
                    "by_day":[{"day":"2026-12-04","visits":9,"user_id":"private"}],
                    "conversion_radar":{"counts":{"visits":9,"checkout_visits":2,"visit_id":"private"}}}
            }
            Path(tmp,"scope-test.json").write_text(json.dumps(source))
            items=exporter.export(tmp)
        self.assertEqual(len(items),1)
        self.assertEqual(items[0]["summary"],{"visits":9,"checkout_click":2})
        self.assertEqual(items[0]["by_day"],[{"visits":9,"day":"2026-12-04"}])
        self.assertNotIn("secret@example.com",json.dumps(items))
        self.assertNotIn("private",json.dumps(items))


if __name__=="__main__":
    unittest.main()
