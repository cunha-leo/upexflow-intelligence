"""Contract checks for the HUB07 *staged, unapplied* PostgreSQL migration."""
import re
import unittest
from pathlib import Path

SQL = (Path(__file__).resolve().parents[1] / "integrations" /
       "diagnostics" / "001_diagnostics_schema.sql").read_text(encoding="utf-8")


class DiagnosticsSchemaContract(unittest.TestCase):
    def test_isolated_schema_and_three_entities(self):
        self.assertIn("CREATE SCHEMA IF NOT EXISTS upex_diagnostics", SQL)
        for table in ("submissions", "events", "outbox"):
            self.assertIn(f"upex_diagnostics.{table}", SQL)

    def test_independent_receipts_and_idempotence(self):
        self.assertRegex(SQL, r"UNIQUE\s*\(\s*submission_id\s*,\s*destination\s*\)")
        self.assertIn("'email','desk'", SQL)
        self.assertIn("event_id UUID PRIMARY KEY", SQL)

    def test_no_ads_database_or_unsafe_privileges(self):
        for forbidden in ("ALTER TABLE analytics_events", "mapa_analytics_app",
                          "trade_analytics_app", "GRANT ALL", "DROP TABLE"):
            self.assertNotIn(forbidden, SQL)
        self.assertIn("REVOKE ALL ON SCHEMA upex_diagnostics FROM PUBLIC", SQL)

    def test_consent_retention_and_delivery_are_explicit(self):
        for field in ("consent_at", "consent_version", "ai_processing_authorized",
                      "retention_until", "pdf_reference", "provider_message_id"):
            self.assertIn(field, SQL)


if __name__ == "__main__":
    unittest.main()
