import sys
import unittest
from pathlib import Path
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from modules.integrations import legacy_read as legacy


class LegacyReadTests(unittest.TestCase):
    def test_overview_sanitizes_personal_details(self):
        fake={"generated_at":"2026-12-15T00:00:00Z",
              "analytics":{"summary":{"visits":12,"clicks":3,"visitor_email":"private@example.com",
                                      "visit_id":"secret"}},
              "meta":{"available":False},"landing":{"ok":True},
              "limits":{"hotmart_external_verified":False},"errors":["source_unavailable"]}
        with patch.object(legacy,"_fetch",return_value=fake):
            result=legacy.overview(lambda *a:[{"portfolios":2,"products":3,"campaigns":14,
                                                "legacy_active":3,"events":0}],3)
        self.assertTrue(result["legacy"]["reachable"])
        self.assertFalse(result["legacy"]["meta_available"])
        self.assertEqual(result["legacy"]["analytics_metrics"],{"visits":12,"clicks":3})
        self.assertNotIn("private@example.com",str(result))
        self.assertTrue(result["legacy_required"])

    def test_source_failure_preserves_counts_and_degraded_status(self):
        with patch.object(legacy,"_fetch",side_effect=OSError("network")):
            result=legacy.overview(lambda *a:[{"portfolios":2,"products":3,"campaigns":14,
                                                "legacy_active":3,"events":0}],3)
        self.assertFalse(result["legacy"]["reachable"])
        self.assertEqual(result["registry"]["campaigns"],14)

    def test_diagnostics_does_not_expose_recent_records(self):
        with patch.object(legacy,"_fetch",return_value={"state":"ready",
                              "totals":{"total":20,"leads":5,"email":"secret"},
                              "recent":[{"email":"private@example.com"}]}):
            result=legacy.diagnostics(30)
        self.assertNotIn("private@example.com",str(result))
        self.assertEqual(result["totals"],{"total":20,"leads":5})

    def test_rejects_unknown_routes_and_windows(self):
        self.assertIsNone(legacy.get("/api/unknown","",None))
        self.assertEqual(legacy.get("/api/operations/overview","days=999",None)[0],400)

if __name__ == "__main__":
    unittest.main()
