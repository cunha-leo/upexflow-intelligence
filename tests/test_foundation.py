import ast
import pathlib
import unittest

ROOT = pathlib.Path(__file__).resolve().parents[1]

class FoundationTests(unittest.TestCase):
    def test_python_syntax(self):
        ast.parse((ROOT / "apps/api/main.py").read_text(encoding="utf-8-sig"))

    def test_single_service_serves_dashboard(self):
        source=(ROOT / "apps/api/main.py").read_text(encoding="utf-8-sig")
        self.assertIn("with_name(", source)
        self.assertIn("0.0.0.0", source)
        self.assertIn("Path(__file__)", source)

    def test_schemas_and_unique_keys(self):
        sql = (ROOT / "database/migrations/001_initial.sql").read_text(encoding="utf-8-sig")
        for fragment in ("CREATE SCHEMA IF NOT EXISTS core", "CREATE SCHEMA IF NOT EXISTS marketing", "UNIQUE(product_id,external_id)"):
            self.assertIn(fragment, sql)

    def test_admin_write_guard(self):
        source = (ROOT / "apps/api/main.py").read_text(encoding="utf-8-sig")
        self.assertIn('INTELLIGENCE_ADMIN_TOKEN', source)
        self.assertIn('hmac.compare_digest', source)

    def test_no_public_purchase_ingestion(self):
        source = (ROOT / "apps/api/main.py").read_text(encoding="utf-8-sig")
        self.assertNotIn('/api/events', source)
        self.assertNotIn('/api/webhooks/hotmart', source)

if __name__ == "__main__":
    unittest.main()
