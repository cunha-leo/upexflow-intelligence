import os
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'dashboard'))
from unittest.mock import patch

from campaign_scope import query_campaign
from meta_insights import report


class CampaignScopeSafetyTests(unittest.TestCase):
    def test_unknown_campaign_rejected_before_database(self):
        with patch("campaign_scope._db_connect", side_effect=AssertionError("DB must not be touched")):
            with self.assertRaises(ValueError):
                query_campaign("all", "2026-12-04T19:30:00-03:00", 7)

    def test_invalid_window_rejected_before_database(self):
        with patch("campaign_scope._db_connect", side_effect=AssertionError("DB must not be touched")):
            with self.assertRaises(ValueError):
                query_campaign("mapa_criterio_t03_202612", "2026-12-04T19:30:00-03:00", 30)

    def test_timezone_required(self):
        with patch("campaign_scope._db_connect", side_effect=AssertionError("DB must not be touched")):
            with self.assertRaises(ValueError):
                query_campaign("mapa_criterio_t03_202612", "2026-12-04T19:30:00", 7)

    def test_missing_meta_token_does_not_call_api(self):
        with patch.dict(os.environ, {"MAPA_META_TOKEN_FILE": ""}):
            result = report(campaign="mapa_criterio_t03_202612")
        self.assertFalse(result["available"])
        self.assertEqual(result["reason"], "authorization_required")


if __name__ == "__main__":
    unittest.main()
