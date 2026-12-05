import os
import sys
import unittest
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "dashboard"))

from campaign_scope import query_campaign
from meta_insights import report


class FakeResponse:
    status = 200

    def __enter__(self):
        return self

    def __exit__(self, *args):
        return False

    def read(self, size=-1):
        return b'{"data":[]}'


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

    def test_database_password_environment_secret_supported(self):
        with patch.dict(os.environ, {"INTELLIGENCE_DB_PASSWORD": "db-secret-test"}):
            with patch("campaign_scope.psycopg2.connect") as connect:
                from campaign_scope import _db_connect
                _db_connect()
                self.assertEqual(connect.call_args.kwargs["password"], "db-secret-test")

    def test_missing_meta_token_does_not_call_api(self):
        with patch.dict(os.environ, {"MAPA_META_TOKEN_FILE": "", "MAPA_META_ACCESS_TOKEN": ""}):
            result = report(campaign="mapa_criterio_t03_202612", force=True)
        self.assertFalse(result["available"])
        self.assertEqual(result["reason"], "authorization_required")

    def test_masked_environment_token_is_supported(self):
        seen = {}

        def fake_fetch(request, timeout):
            seen["authorization"] = request.get_header("Authorization")
            return FakeResponse()

        with patch.dict(os.environ, {"MAPA_META_TOKEN_FILE": "", "MAPA_META_ACCESS_TOKEN": "x" * 48}):
            result = report(fetch=fake_fetch, force=True, campaign="mapa_criterio_t03_202612")
        self.assertTrue(result["available"])
        self.assertEqual(result["source_mode"], "meta_api")
        self.assertEqual(seen["authorization"], "Bearer " + "x" * 48)
        self.assertNotIn("x" * 48, str(result))


if __name__ == "__main__":
    unittest.main()
