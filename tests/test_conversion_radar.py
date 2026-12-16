"""Behavioral contract for the migrated, read-only MAPA Conversion Radar."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from modules.marketing.analytics.conversion_radar import aggregate


class ConversionRadarCompatibilityTests(unittest.TestCase):
    def test_three_distinct_journeys_without_invented_sales(self):
        visits=[{"visit_id":"a"}, {"visit_id":"b"}, {"visit_id":"c"}]
        events=[
            {"visit_id":"a","event":"page_view","landing_version":"r8"},
            {"visit_id":"a","event":"app_interest_click"},
            {"visit_id":"a","event":"checkout_click"},
            {"visit_id":"b","event":"page_view","landing_version":"r8"},
            {"visit_id":"b","event":"checkout_click"},
            {"visit_id":"c","event":"checkout_click"},
            {"visit_id":"c","event":"page_view","landing_version":"r7"},
            {"visit_id":"outside","event":"page_view","landing_version":"r8"},
            {"visit_id":"outside","event":"checkout_click"}
        ]
        hotmart=[
            {"event_type":"PURCHASE_APPROVED","events":2},
            {"event_type":"PURCHASE_REFUNDED","events":1}
        ]
        result=aggregate(events,visits,hotmart)
        counts=result["counts"]
        self.assertEqual(counts["visits"],3)
        self.assertEqual(counts["checkout_visits"],3)
        self.assertEqual(counts["after_exploration"],1)
        self.assertEqual(counts["without_prior_signal"],1)
        self.assertEqual(counts["unclassified"],1)
        self.assertEqual(counts["app_interest_visits"],1)
        self.assertEqual(counts["app_before_checkout"],1)
        self.assertEqual(result["hotmart"]["matched_notifications"],3)
        self.assertEqual(result["hotmart"]["approved_notifications"],2)
        self.assertIsNone(result["hotmart"]["approved_unique_purchases"])
        self.assertEqual(len(result["by_version"]),2)

    def test_rejects_invalid_hotmart_aggregate(self):
        with self.assertRaises(RuntimeError):
            aggregate([],[],[{"event_type":"PURCHASE_APPROVED","events":-1}])

    def test_ignores_out_of_scope_events(self):
        result=aggregate([{"visit_id":"intruder","event":"checkout_click"}],
                         [{"visit_id":"valid"}],[])
        self.assertEqual(result["counts"]["checkout_visits"],0)
        self.assertEqual(result["counts"]["visits"],1)

    def test_does_not_expose_identifiers_in_output(self):
        value=aggregate([{"visit_id":"secret","event":"page_view",
                           "landing_version":"r8"}],[{"visit_id":"secret"}],[])
        self.assertNotIn("secret",str(value))

if __name__=="__main__":
    unittest.main()
