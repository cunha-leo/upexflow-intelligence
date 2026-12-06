"""Pure synthetic tests: no Meta, Hotmart, PostgreSQL, personal data or API traffic."""
import json
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "dashboard"))
from conversion_radar import aggregate


class ConversionRadarTests(unittest.TestCase):
    @staticmethod
    def ev(visit, name, version="mapa-r5101-20261204-telemetry-r1", slot=""):
        return {"visit_id": visit, "event": name, "landing_version": version, "slot": slot}

    def test_prior_signals_not_after_checkout_and_unique_visits(self):
        events = [
            self.ev("A", "page_view"),
            self.ev("A", "checkout_click"),
            self.ev("A", "app_interest_click"),  # after checkout; must NOT retroact
            self.ev("A", "checkout_click"),  # duplicate
            self.ev("B", "page_view"),
            self.ev("B", "section_view", slot="personagens"),
            self.ev("B", "checkout_click"),
            self.ev("C", "page_view"),
            self.ev("C", "app_interest_click"),
            self.ev("C", "checkout_click"),
            self.ev("D", "page_view"),
            self.ev("D", "app_interest_click"),  # interest but not checkout
            self.ev("E", "checkout_click", "legacy"),  # checkout before page view
            self.ev("E", "page_view", "legacy"),
            self.ev("X", "page_view"),  # not an accepted campaign visit
            self.ev("X", "checkout_click"),
        ]
        good = [{"visit_id": v} for v in "ABCDE"]
        hotmart = [
            {"event_type": "PURCHASE_APPROVED", "events": 2, "origin_code": "ma-private"},
            {"event_type": "PURCHASE_REFUNDED", "events": 1, "origin_code": "ma-private"},
        ]
        d = aggregate(events, good, hotmart)
        self.assertEqual(d["counts"], {
            "visits": 5, "app_interest_visits": 3,
            "checkout_visits": 4, "after_exploration": 2,
            "without_prior_signal": 1, "unclassified": 1,
            "app_before_checkout": 1, "section_before_checkout": 1,
        })
        self.assertEqual(d["hotmart"]["matched_notifications"], 3)
        self.assertEqual(d["hotmart"]["approved_notifications"], 2)
        self.assertIsNone(d["hotmart"]["approved_unique_purchases"])
        serialized = json.dumps(d)
        self.assertNotIn("visit_id", serialized)
        self.assertNotIn("ma-private", serialized)
        self.assertNotIn("PURCHASE_REFUNDED", serialized)
        versions = {v["landing_version"]: v for v in d["by_version"]}
        self.assertEqual(versions["legacy"]["unclassified"], 1)
        self.assertEqual(versions["mapa-r5101-20261204-telemetry-r1"]["visits"], 4)

    def test_initial_hero_intersection_does_not_count_as_exploration(self):
        events = [
            self.ev("initial", "page_view"),
            self.ev("initial", "section_view", slot="topo"),
            self.ev("initial", "section_view", slot="dor"),
            self.ev("initial", "checkout_click"),
            self.ev("deeper", "page_view"),
            self.ev("deeper", "section_view", slot="metodo"),
            self.ev("deeper", "checkout_click"),
        ]
        d = aggregate(events, [{"visit_id": "initial"}, {"visit_id": "deeper"}], [])
        self.assertEqual(d["counts"]["without_prior_signal"], 1)
        self.assertEqual(d["counts"]["after_exploration"], 1)
        self.assertEqual(d["counts"]["section_before_checkout"], 1)

    def test_scroll_and_engagement_classify_only_when_before_click(self):
        events = [
            self.ev("1", "page_view"),
            self.ev("1", "scroll_25"),
            self.ev("1", "checkout_click"),
            self.ev("2", "page_view"),
            self.ev("2", "checkout_click"),
            self.ev("2", "engaged_10"),
        ]
        d = aggregate(events, [{"visit_id": "1"}, {"visit_id": "2"}], [])
        self.assertEqual(d["counts"]["after_exploration"], 1)
        self.assertEqual(d["counts"]["without_prior_signal"], 1)
        self.assertEqual(d["hotmart"]["matched_notifications"], 0)

    def test_empty_valid_aggregate_is_zero_but_missing_data_is_not(self):
        d = aggregate([], [], [])
        self.assertEqual(d["counts"]["visits"], 0)
        self.assertEqual(d["counts"]["checkout_visits"], 0)
        self.assertEqual(d["by_version"], [])

    def test_invalid_webhook_count_is_rejected(self):
        with self.assertRaises(RuntimeError):
            aggregate([], [], [{"event_type": "PURCHASE_APPROVED", "events": -1}])
        with self.assertRaises(RuntimeError):
            aggregate([], [], [{"event_type": "PURCHASE_APPROVED", "events": "4"}])

    def test_pre_pageview_event_is_uncertain_not_direct(self):
        d = aggregate([
            self.ev("z", "engaged_10"), self.ev("z", "checkout_click"),
            self.ev("z", "page_view"),
        ], [{"visit_id": "z"}], [])
        self.assertEqual(d["counts"]["unclassified"], 1)
        self.assertEqual(d["counts"]["without_prior_signal"], 0)


if __name__ == "__main__":
    unittest.main()
